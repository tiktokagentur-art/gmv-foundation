"""Upgrade the staging schema and verify the committed database state."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, select

from app.config import database_url
from app.db import SchemaMeta

ROOT = Path(__file__).resolve().parents[1]


def read_schema() -> tuple[tuple[str, ...], list[str]]:
    url = database_url()
    if url is None:
        raise RuntimeError("Database configuration is missing")

    engine = create_engine(url.get_secret_value(), connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            connection.execution_options(postgresql_readonly=True)
            revisions = MigrationContext.configure(connection).get_current_heads()
            versions = list(connection.scalars(select(SchemaMeta.version)))
            return revisions, versions
    finally:
        engine.dispose()


def main() -> int:
    if (
        os.environ.get("RAILWAY_ENVIRONMENT_NAME") != "staging"
        or os.environ.get("RAILWAY_PROJECT_NAME", "GMV-V3") != "GMV-V3"
    ):
        print("PROD_DENY", file=sys.stderr)
        return 1

    try:
        # Alembic and driver diagnostics may include connection details.
        subprocess.run(
            [sys.executable, "-m", "alembic", "-c", "alembic.ini", "upgrade", "head"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        print("Migration failed", file=sys.stderr)
        return 1

    try:
        revisions, versions = read_schema()
    except Exception:
        print("Schema readback failed", file=sys.stderr)
        return 1

    if revisions != ("0005",) or versions != ["1"]:
        print("Unexpected schema state", file=sys.stderr)
        return 1

    print(f"{revisions[0]}\n{versions[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
