"""Portal T2: upgrade/downgrade of the fictional catalog and workflow tables."""

from __future__ import annotations

import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

_CREDENTIAL_COLUMNS = (
    "created_at",
    "expires_at",
    "id",
    "identity_id",
    "key_hash",
    "kind",
    "prefix",
    "revoked_at",
)

PORTAL_TABLES = (
    "portal_creators",
    "portal_sellers",
    "portal_products",
    "portal_campaigns",
    "portal_interests",
    "portal_sample_requests",
    "portal_decisions",
    "portal_video_links",
    "portal_feedback_items",
)
FORBIDDEN_COLUMNS = {
    "name",
    "personenname",
    "email",
    "telefon",
    "preis",
    "firmenliste",
    "phone",
    "price",
    "password",
    "secret",
    "token",
    "plaintext",
}
DIRECTORY_COLUMNS = (
    "data_source",
    "id",
    "label",
    "legal_basis",
    "region",
    "role",
    "status",
)
FIKTIV_LEGAL = "platzhalter-bis-datenschutzpruefung"


def _engine(database_url: str) -> Engine:
    return create_engine(database_url, connect_args={"connect_timeout": 5})


def _public_tables(connection) -> list[str]:
    rows = connection.execute(
        text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY table_name"
        )
    )
    return [row.table_name for row in rows]


def _columns(connection, table: str) -> list[str]:
    rows = connection.execute(
        text(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = :table "
            "ORDER BY column_name"
        ),
        {"table": table},
    )
    return [row.column_name for row in rows]


def _counts(connection, table: str) -> int:
    return connection.execute(text(f"SELECT count(*) FROM {table}")).scalar()  # noqa: S608


def test_portal_upgrade_is_additive_and_reversible(database_url: str) -> None:
    config = Config("alembic.ini")
    try:
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        _assert_portal_schema(database_url)
        command.downgrade(config, "0002")
        _assert_portal_absent(database_url)
        command.upgrade(config, "head")
        _assert_portal_schema(database_url)
        command.downgrade(config, "0002")
        _assert_portal_absent(database_url)
    finally:
        command.upgrade(config, "head")


def test_portal_accepts_fictional_flow_and_rejects_real_data_shapes(database_url: str) -> None:
    config = Config("alembic.ini")
    engine = _engine(database_url)
    try:
        command.upgrade(config, "head")
        seller_id, decision_id = _insert_fictional_flow(engine)
        _reject_invalid_entries(engine, seller_id, decision_id)
    finally:
        _cleanup_portal_rows(engine)
        engine.dispose()
        command.upgrade(config, "head")


def _assert_portal_schema(database_url: str) -> None:
    engine = _engine(database_url)
    try:
        with engine.connect() as connection:
            tables = _public_tables(connection)
            for name in PORTAL_TABLES:
                assert name in tables
            assert "schema_meta" in tables
            assert "credentials" in tables
            creds = _columns(connection, "credentials")
            assert creds == list(_CREDENTIAL_COLUMNS)
            assert _columns(connection, "schema_meta") == ["applied_at", "version"]
            assert _columns(connection, "portal_creators") == list(DIRECTORY_COLUMNS)
            assert _columns(connection, "portal_sellers") == list(DIRECTORY_COLUMNS)
            assert _columns(connection, "portal_products") == ["id", "label", "seller_id"]
            all_cols = []
            for name in PORTAL_TABLES:
                cols = _columns(connection, name)
                all_cols.extend(cols)
                assert _counts(connection, name) == 0
            assert FORBIDDEN_COLUMNS.isdisjoint(all_cols)
            version = connection.execute(text("SELECT version FROM schema_meta")).one()
            assert version.version == "1"
    finally:
        engine.dispose()


def _assert_portal_absent(database_url: str) -> None:
    engine = _engine(database_url)
    try:
        with engine.connect() as connection:
            tables = _public_tables(connection)
            for name in PORTAL_TABLES:
                assert name not in tables
            assert "credentials" in tables
            assert "schema_meta" in tables
            assert _columns(connection, "credentials") == list(_CREDENTIAL_COLUMNS)
            version = connection.execute(text("SELECT version FROM schema_meta")).one()
            assert version.version == "1"
    finally:
        engine.dispose()


def _directory_insert(table: str, role: str) -> tuple[str, dict[str, object]]:
    entry_id = uuid.uuid4()
    return (
        f"INSERT INTO {table} (id, role, label, region, data_source, legal_basis, status) "
        "VALUES (:id, :role, :label, :region, :data_source, :legal_basis, :status)",
        {
            "id": entry_id,
            "role": role,
            "label": "Nordlicht Haushalt (fiktiv)" if role == "seller" else "Rolle Creator Elbe",
            "region": "Fiktive Testregion Nord",
            "data_source": "Fiktives Pilotbeispiel",
            "legal_basis": FIKTIV_LEGAL,
            "status": "fiktiv",
        },
    )


def _insert_fictional_flow(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    seller_sql, seller = _directory_insert("portal_sellers", "seller")
    creator_sql, creator = _directory_insert("portal_creators", "creator")
    product_id = uuid.uuid4()
    campaign_id = uuid.uuid4()
    interest_id = uuid.uuid4()
    request_id = uuid.uuid4()
    decision_id = uuid.uuid4()
    video_id = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(text(seller_sql), seller)
        connection.execute(text(creator_sql), creator)
        connection.execute(
            text(
                "INSERT INTO portal_products (id, seller_id, label) "
                "VALUES (:id, :seller_id, :label)"
            ),
            {
                "id": product_id,
                "seller_id": seller["id"],
                "label": "Fiktiver Faltkorb",
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_campaigns (id, product_id, video_format, sample_available) "
                "VALUES (:id, :product_id, :video_format, :sample_available)"
            ),
            {
                "id": campaign_id,
                "product_id": product_id,
                "video_format": "portrait",
                "sample_available": True,
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_interests (id, campaign_id, creator_id) "
                "VALUES (:id, :campaign_id, :creator_id)"
            ),
            {
                "id": interest_id,
                "campaign_id": campaign_id,
                "creator_id": creator["id"],
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_sample_requests (id, interest_id, quantity) "
                "VALUES (:id, :interest_id, :quantity)"
            ),
            {"id": request_id, "interest_id": interest_id, "quantity": 1},
        )
        connection.execute(
            text(
                "INSERT INTO portal_decisions (id, sample_request_id, outcome, reason) "
                "VALUES (:id, :sample_request_id, :outcome, :reason)"
            ),
            {
                "id": decision_id,
                "sample_request_id": request_id,
                "outcome": "approved",
                "reason": "Fiktives Muster ist verfuegbar.",
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_video_links (id, decision_id, decision_outcome, video_url) "
                "VALUES (:id, :decision_id, :decision_outcome, :video_url)"
            ),
            {
                "id": video_id,
                "decision_id": decision_id,
                "decision_outcome": "approved",
                "video_url": "https://example.invalid/videos/faltkorb",
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_feedback_items (id, video_link_id, note) "
                "VALUES (:id, :video_link_id, :note)"
            ),
            {
                "id": uuid.uuid4(),
                "video_link_id": video_id,
                "note": "Fiktives Feedback zur Darstellung im Hochformat.",
            },
        )
        counts = {
            name: connection.execute(text(f"SELECT count(*) FROM {name}")).scalar()  # noqa: S608
            for name in PORTAL_TABLES
        }
    assert all(count == 1 for count in counts.values())
    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO portal_decisions "
                    "(id, sample_request_id, outcome, reason) "
                    "VALUES (:id, :sample_request_id, :outcome, :reason)"
                ),
                {
                    "id": uuid.uuid4(),
                    "sample_request_id": request_id,
                    "outcome": "rejected",
                    "reason": "Zweite fiktive Entscheidung zur selben Anfrage.",
                },
            )
    rejected_request_id = uuid.uuid4()
    rejected_decision_id = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO portal_sample_requests (id, interest_id, quantity) "
                "VALUES (:id, :interest_id, :quantity)"
            ),
            {"id": rejected_request_id, "interest_id": interest_id, "quantity": 1},
        )
        connection.execute(
            text(
                "INSERT INTO portal_decisions (id, sample_request_id, outcome, reason) "
                "VALUES (:id, :sample_request_id, :outcome, :reason)"
            ),
            {
                "id": rejected_decision_id,
                "sample_request_id": rejected_request_id,
                "outcome": "rejected",
                "reason": "Fiktives Muster ist nicht verfuegbar.",
            },
        )
    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO portal_video_links "
                    "(id, decision_id, decision_outcome, video_url) "
                    "VALUES (:id, :decision_id, :decision_outcome, :video_url)"
                ),
                {
                    "id": uuid.uuid4(),
                    "decision_id": rejected_decision_id,
                    "decision_outcome": "approved",
                    "video_url": "https://example.invalid/videos/abgelehnt",
                },
            )
    return seller["id"], decision_id


def _constraint_name(exc: IntegrityError) -> str:
    diag = getattr(exc.orig, "diag", None)
    name = getattr(diag, "constraint_name", None) if diag is not None else None
    if not name:
        raise AssertionError(f"kein Constraint-Name in IntegrityError: {exc.orig!r}")
    return name


def _cleanup_portal_rows(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE " + ", ".join(PORTAL_TABLES) + " CASCADE"))


def _reject_invalid_entries(engine: Engine, seller_id: uuid.UUID, decision_id: uuid.UUID) -> None:
    _seller_sql, seller = _directory_insert("portal_sellers", "seller")
    insert_seller = (
        "INSERT INTO portal_sellers (id, role, label, region, data_source, legal_basis, status) "
    )
    cases = [
        (
            insert_seller
            + "VALUES (:id, 'creator', :label, :region, :data_source, :legal_basis, :status)",
            {**seller, "id": uuid.uuid4()},
            "portal_sellers_role_check",
        ),
        (
            insert_seller
            + "VALUES (:id, :role, :label, :region, :data_source, 'andere-grundlage', :status)",
            {**seller, "id": uuid.uuid4()},
            "portal_sellers_pilot_check",
        ),
        (
            insert_seller
            + "VALUES (:id, :role, :label, :region, :data_source, :legal_basis, 'produktiv')",
            {**seller, "id": uuid.uuid4()},
            "portal_sellers_pilot_check",
        ),
        (
            "INSERT INTO portal_products (id, seller_id, label) VALUES (:id, :seller_id, '')",
            {"id": uuid.uuid4(), "seller_id": seller_id},
            "portal_products_label_check",
        ),
        (
            "INSERT INTO portal_video_links (id, decision_id, decision_outcome, video_url) "
            "VALUES (:id, :decision_id, 'approved', 'https://example.com/not-fiktiv')",
            {"id": uuid.uuid4(), "decision_id": decision_id},
            "portal_video_links_url_check",
        ),
    ]
    for statement, params, constraint in cases:
        with pytest.raises(IntegrityError) as err:
            with engine.begin() as connection:
                connection.execute(text(statement), params)
        assert _constraint_name(err.value) == constraint


ACCESS_TABLES = ("portal_idempotency_keys", "portal_workload_scopes")


def test_access_migration_0004_upgrade_and_downgrade(database_url: str) -> None:
    config = Config("alembic.ini")
    engine = _engine(database_url)
    try:
        command.upgrade(config, "head")
        with engine.connect() as connection:
            tables = _public_tables(connection)
            for name in ACCESS_TABLES:
                assert name in tables
                assert _counts(connection, name) == 0
            assert _columns(connection, "portal_idempotency_keys") == [
                "created_at",
                "id",
                "key",
                "operation",
                "request_hash",
                "response_body",
                "response_status",
                "workload",
            ]
            assert _columns(connection, "portal_workload_scopes") == [
                "granted_at",
                "identity_id",
                "scope",
            ]
        _reject_invalid_access_rows(engine)
        command.downgrade(config, "0003")
        with engine.connect() as connection:
            tables = _public_tables(connection)
            for name in ACCESS_TABLES:
                assert name not in tables
            for name in PORTAL_TABLES:
                assert name in tables
            assert "credentials" in tables
        command.upgrade(config, "head")
        with engine.connect() as connection:
            for name in ACCESS_TABLES:
                assert name in _public_tables(connection)
    finally:
        command.upgrade(config, "head")
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE portal_idempotency_keys, portal_workload_scopes"))
        engine.dispose()


def test_directory_bindings_migration_0005_upgrade_and_downgrade(database_url: str) -> None:
    config = Config("alembic.ini")
    engine = _engine(database_url)
    table = "portal_directory_bindings"
    insert_binding = text(
        "INSERT INTO portal_directory_bindings (identity_id, role, entry_id) "
        "VALUES (:identity_id, :role, :entry_id)"
    )
    binding = {"identity_id": uuid.uuid4(), "role": "seller", "entry_id": uuid.uuid4()}
    try:
        command.upgrade(config, "0005")
        with engine.connect() as connection:
            assert _columns(connection, table) == ["entry_id", "identity_id", "role"]
            assert _counts(connection, table) == 0
        with engine.begin() as connection:
            connection.execute(insert_binding, binding)
            connection.execute(
                insert_binding,
                {"identity_id": uuid.uuid4(), "role": "creator", "entry_id": uuid.uuid4()},
            )
        with pytest.raises(IntegrityError) as duplicate, engine.begin() as connection:
            connection.execute(insert_binding, {**binding, "role": "creator"})
        assert _constraint_name(duplicate.value) == "portal_directory_bindings_pkey"
        with pytest.raises(IntegrityError) as invalid_role, engine.begin() as connection:
            connection.execute(
                insert_binding, {**binding, "identity_id": uuid.uuid4(), "role": "admin"}
            )
        assert _constraint_name(invalid_role.value) == "portal_directory_bindings_role_check"

        command.downgrade(config, "0004")
        with engine.connect() as connection:
            tables = _public_tables(connection)
            assert table not in tables
            assert set((*PORTAL_TABLES, *ACCESS_TABLES, "credentials")).issubset(tables)
        command.upgrade(config, "0005")
        with engine.connect() as connection:
            assert _counts(connection, table) == 0
    finally:
        command.upgrade(config, "head")
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE portal_directory_bindings"))
        engine.dispose()


def _reject_invalid_access_rows(engine: Engine) -> None:
    identity = uuid.uuid4()
    row = {
        "id": uuid.uuid4(),
        "w": identity,
        "o": "POST /v1/portal/campaigns",
        "k": "fiktiver-schluessel",
        "h": "a" * 64,
        "s": 201,
        "b": '{"id": "fiktiv"}',
    }
    insert = text(
        "INSERT INTO portal_idempotency_keys "
        "(id, workload, operation, key, request_hash, response_status, response_body) "
        "VALUES (:id, :w, :o, :k, :h, :s, CAST(:b AS jsonb))"
    )
    with engine.begin() as connection:
        connection.execute(insert, row)
    with pytest.raises(IntegrityError) as duplicate, engine.begin() as connection:
        connection.execute(insert, {**row, "id": uuid.uuid4()})
    assert "portal_idempotency_keys_workload_operation_key_key" in str(duplicate.value)
    with pytest.raises(IntegrityError) as bad_hash, engine.begin() as connection:
        connection.execute(insert, {**row, "id": uuid.uuid4(), "k": "anderer", "h": "xyz"})
    assert "portal_idempotency_keys_hash_check" in str(bad_hash.value)
    with pytest.raises(IntegrityError) as bad_status, engine.begin() as connection:
        connection.execute(insert, {**row, "id": uuid.uuid4(), "k": "anderer", "s": 500})
    assert "portal_idempotency_keys_status_check" in str(bad_status.value)
    grant = text("INSERT INTO portal_workload_scopes (identity_id, scope) VALUES (:i, :s)")
    with engine.begin() as connection:
        connection.execute(grant, {"i": identity, "s": "portal.read"})
    with pytest.raises(IntegrityError) as twice, engine.begin() as connection:
        connection.execute(grant, {"i": identity, "s": "portal.read"})
    assert "portal_workload_scopes_pkey" in str(twice.value)
    with pytest.raises(IntegrityError) as unknown, engine.begin() as connection:
        connection.execute(grant, {"i": identity, "s": "portal.root"})
    assert "portal_workload_scopes_scope_check" in str(unknown.value)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE portal_idempotency_keys, portal_workload_scopes"))
