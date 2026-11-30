from __future__ import annotations

import importlib.util
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest
import sqlalchemy
from alembic import context
from pydantic import SecretStr

from app import config

script_path = Path(__file__).resolve().parents[1] / "scripts" / "predeploy_migrate.py"
spec = importlib.util.spec_from_file_location("predeploy_migrate", script_path)
if spec is None or spec.loader is None:
    raise ImportError(f"Cannot load {script_path}")
predeploy_migrate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(predeploy_migrate)


@pytest.fixture
def staging(monkeypatch):
    monkeypatch.setenv("RAILWAY_ENVIRONMENT_NAME", "staging")
    monkeypatch.setenv("RAILWAY_PROJECT_NAME", "GMV-V3")


@pytest.mark.parametrize(
    ("environment", "project"),
    [
        ("production", "GMV-V3"),
        (None, "GMV-V3"),
        ("", "GMV-V3"),
        ("unknown", "GMV-V3"),
        ("staging ", "GMV-V3"),
        ("staging", "other"),
        ("staging", ""),
    ],
)
def test_guard_denies_before_database_work(monkeypatch, capsys, environment, project):
    for name, value in (
        ("RAILWAY_ENVIRONMENT_NAME", environment),
        ("RAILWAY_PROJECT_NAME", project),
    ):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    run = Mock()
    read_schema = Mock()
    monkeypatch.setattr(predeploy_migrate.subprocess, "run", run)
    monkeypatch.setattr(predeploy_migrate, "read_schema", read_schema)

    assert predeploy_migrate.main() != 0
    run.assert_not_called()
    read_schema.assert_not_called()
    assert capsys.readouterr() == ("", "PROD_DENY\n")


@pytest.mark.parametrize("project_present", [True, False])
def test_staging_upgrades_then_reads_schema(staging, monkeypatch, capsys, project_present):
    if not project_present:
        monkeypatch.delenv("RAILWAY_PROJECT_NAME")
    steps = Mock()
    steps.read_schema.return_value = (("0005",), ["1"])
    monkeypatch.setattr(predeploy_migrate.subprocess, "run", steps.upgrade)
    monkeypatch.setattr(predeploy_migrate, "read_schema", steps.read_schema)

    if not project_present:
        assert predeploy_migrate.main() != 0
        steps.upgrade.assert_not_called()
        steps.read_schema.assert_not_called()
        assert capsys.readouterr() == ("", "PROD_DENY\n")
        return

    assert predeploy_migrate.main() == 0
    steps.upgrade.assert_called_once_with(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "0005"],
        cwd=predeploy_migrate.ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    assert [call[0] for call in steps.mock_calls] == ["upgrade", "read_schema"]
    assert capsys.readouterr() == ("0005\n1\n", "")


def test_upgrade_failure_has_static_error_and_skips_readback(staging, monkeypatch, capsys):
    failure = subprocess.CalledProcessError(1, ["alembic"], stderr="private diagnostic")
    monkeypatch.setattr(predeploy_migrate.subprocess, "run", Mock(side_effect=failure))
    read_schema = Mock()
    monkeypatch.setattr(predeploy_migrate, "read_schema", read_schema)

    assert predeploy_migrate.main() != 0
    read_schema.assert_not_called()
    assert capsys.readouterr() == ("", "Migration failed\n")


@pytest.mark.parametrize(
    "state", [((), ["1"]), (("0004",), ["1"]), (("0005",), []), (("0005",), ["1", "2"])]
)
def test_unexpected_readback_fails(staging, monkeypatch, capsys, state):
    monkeypatch.setattr(predeploy_migrate.subprocess, "run", Mock())
    monkeypatch.setattr(predeploy_migrate, "read_schema", Mock(return_value=state))

    assert predeploy_migrate.main() != 0
    assert capsys.readouterr() == ("", "Unexpected schema state\n")


def test_readback_uses_a_read_only_connection(monkeypatch):
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.scalars.return_value = ["1"]
    migration_context = Mock()
    migration_context.configure.return_value.get_current_heads.return_value = ("0005",)
    monkeypatch.setattr(predeploy_migrate, "database_url", lambda: SecretStr("test-only"))
    monkeypatch.setattr(predeploy_migrate, "create_engine", Mock(return_value=engine))
    monkeypatch.setattr(predeploy_migrate, "MigrationContext", migration_context)

    assert predeploy_migrate.read_schema() == (("0005",), ["1"])
    connection.execution_options.assert_called_once_with(postgresql_readonly=True)
    migration_context.configure.assert_called_once_with(connection)
    query = connection.scalars.call_args.args[0]
    assert len(query.selected_columns) == 1
    assert query.selected_columns.version.compare(predeploy_migrate.SchemaMeta.__table__.c.version)
    engine.dispose.assert_called_once_with()


def test_migration_sets_lock_timeout_in_transaction_before_upgrade(monkeypatch):
    steps = Mock()
    steps.connect.return_value.__enter__ = Mock(return_value=steps.connection)
    steps.connect.return_value.__exit__ = Mock(return_value=False)
    steps.begin_transaction.return_value.__enter__ = steps.transaction_enter
    steps.begin_transaction.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(config, "database_url", lambda: SecretStr("test-only"))
    monkeypatch.setattr(sqlalchemy, "create_engine", Mock(return_value=steps))
    monkeypatch.setattr(context, "is_offline_mode", lambda: False, raising=False)
    monkeypatch.setattr(context, "configure", steps.configure, raising=False)
    monkeypatch.setattr(context, "begin_transaction", steps.begin_transaction, raising=False)
    monkeypatch.setattr(context, "run_migrations", steps.run_migrations, raising=False)

    runpy.run_path(str(predeploy_migrate.ROOT / "migrations" / "env.py"))

    steps.connection.exec_driver_sql.assert_called_once_with("SET LOCAL lock_timeout = '5s'")
    call_names = [call[0] for call in steps.mock_calls]
    assert (
        call_names.index("transaction_enter")
        < call_names.index("connection.exec_driver_sql")
        < call_names.index("run_migrations")
    )
