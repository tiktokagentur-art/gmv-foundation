"""Local acceptance tests for the two fictional portal identities."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from portal_testidentities import seed_testidentities
from sqlalchemy import JSON, MetaData, create_engine, delete, event, func, insert, select
from sqlalchemy.engine import URL, Connection
from sqlalchemy.orm import Session
from test_portal_routes import (
    _KEPT,
    CAMPAIGN_LIST,
    DECISION_LIST,
    FEEDBACK_ITEM_LIST,
    INTEREST_LIST,
    READ_ROUTES,
    SAMPLE_REQUEST_LIST,
    VIDEO_LINK_LIST,
    WRITE_BODIES,
    WRITE_ROUTES,
    _assert_error,
    _bearer,
    _seed,
    grant_scopes,
)
from test_portal_routes import migrated as migrated
from test_portal_routes import portal_client as portal_client

from app.auth import require_workload_credential
from app.credentials import WorkloadSubject
from app.db import (
    Base,
    portal_campaigns,
    portal_creators,
    portal_decisions,
    portal_feedback_items,
    portal_idempotency_keys,
    portal_interests,
    portal_products,
    portal_sample_requests,
    portal_sellers,
    portal_video_links,
)
from app.main import create_app
from app.portal import InterestCreate, _request_hash, portal_directory_bindings

CONTACT_FIELDS = ("name", "email", "telefon", "adresse")
DIRECTORIES = {"sellers": portal_sellers, "creators": portal_creators}
WRITE_REFERENCES = {
    CAMPAIGN_LIST: {"product_id": "/v1/portal/products"},
    INTEREST_LIST: {"campaign_id": CAMPAIGN_LIST, "creator_id": "/v1/portal/creators"},
    SAMPLE_REQUEST_LIST: {"interest_id": INTEREST_LIST},
    DECISION_LIST: {"sample_request_id": SAMPLE_REQUEST_LIST},
    VIDEO_LINK_LIST: {"decision_id": DECISION_LIST},
    FEEDBACK_ITEM_LIST: {"video_link_id": VIDEO_LINK_LIST},
}
WRITE_TABLES = dict(
    zip(
        WRITE_ROUTES,
        (
            portal_campaigns,
            portal_interests,
            portal_sample_requests,
            portal_decisions,
            portal_video_links,
            portal_feedback_items,
        ),
        strict=True,
    )
)


def _seed_flow(
    connection: Connection, seller_id: uuid.UUID, creator_id: uuid.UUID
) -> dict[str, uuid.UUID]:
    product, campaign, interest, sample, decision, video, feedback = (
        uuid.uuid4() for _ in range(7)
    )
    ids = {}
    for table, fields in (
        (portal_products, dict(id=product, seller_id=seller_id, label="Fiktiver Korb")),
        (
            portal_campaigns,
            dict(id=campaign, product_id=product, video_format="portrait", sample_available=True),
        ),
        (portal_interests, dict(id=interest, campaign_id=campaign, creator_id=creator_id)),
        (portal_sample_requests, dict(id=sample, interest_id=interest, quantity=1)),
        (
            portal_decisions,
            dict(
                id=decision,
                sample_request_id=sample,
                outcome="approved",
                reason="Fiktiver Grund",
            ),
        ),
        (
            portal_video_links,
            dict(id=video, decision_id=decision, video_url="https://example.invalid/fiktiv"),
        ),
        (portal_feedback_items, dict(id=feedback, video_link_id=video, note="Fiktives Feedback")),
    ):
        connection.execute(insert(table), fields)
        resource = table.name.removeprefix("portal_").replace("_", "-")
        ids[f"/v1/portal/{resource}"] = fields["id"]
    return ids


@pytest.fixture
def pilot_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Iterator[tuple]:
    url = URL.create("sqlite", database=str(tmp_path / "portal.sqlite"))
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def sqlite_advisory_lock(connection, _record) -> None:
        # The SQLite cases run sequentially. PostgreSQL uses the real advisory lock.
        connection.create_function("hashtextextended", 2, lambda _name, _seed: 0)
        connection.create_function("pg_advisory_xact_lock", 1, lambda _key: None)

    subjects = {
        resource: WorkloadSubject(uuid.uuid4(), "service", uuid.uuid4())
        for resource in (*DIRECTORIES, "writer")
    }
    scopes = {subject.identity_id: frozenset({"portal.read"}) for subject in subjects.values()}
    writer_id = subjects["writer"].identity_id
    scopes[writer_id] = frozenset({"portal.write", "portal.admin"})
    bound_resources = getattr(request, "param", DIRECTORIES)

    def authenticate(request: Request) -> WorkloadSubject:
        return subjects[request.headers["X-Test-Workload"]]

    try:
        Base.metadata.create_all(
            engine,
            tables=[
                *DIRECTORIES.values(),
                portal_products,
                portal_campaigns,
                portal_interests,
                portal_sample_requests,
                portal_decisions,
                portal_video_links,
                portal_feedback_items,
            ],
        )
        portal_directory_bindings.create(engine)
        idempotency = portal_idempotency_keys.to_metadata(MetaData())
        idempotency.c.response_body.type = JSON()
        for constraint in idempotency.constraints:
            if constraint.name == "portal_idempotency_keys_hash_check":
                constraint.ddl_if(dialect="postgresql")
        idempotency.create(engine)
        rows = seed_testidentities(engine)
        controls = {}
        with engine.begin() as connection:
            for resource, table in DIRECTORIES.items():
                other = {**rows[resource], "id": uuid.uuid4(), "label": "Kontrolle (fiktiv)"}
                connection.execute(insert(table), other)
                controls[resource] = other["id"]
            flow = _seed_flow(connection, rows["sellers"]["id"], rows["creators"]["id"])
            foreign_flow = _seed_flow(connection, controls["sellers"], controls["creators"])
            for resource in bound_resources:
                connection.execute(
                    insert(portal_directory_bindings).values(
                        identity_id=subjects[resource].identity_id,
                        role=rows[resource]["role"],
                        entry_id=rows[resource]["id"],
                    )
                )
        app = create_app()
        app.dependency_overrides[require_workload_credential] = authenticate
        monkeypatch.setattr("app.scopes.scopes_for", scopes.__getitem__)
        monkeypatch.setattr("app.portal.open_session", lambda _url: Session(engine))
        monkeypatch.setenv("DATABASE_URL", str(url))
        headers = {
            resource: {"X-Test-Workload": resource, "X-Request-ID": _KEPT}
            for resource in subjects
        }
        with TestClient(app) as client:
            yield client, rows, headers, flow, engine, writer_id, controls, foreign_flow
    finally:
        engine.dispose()


@pytest.mark.parametrize("resource", DIRECTORIES)
def test_bound_identity_sees_only_its_directory_entry(pilot_client, resource: str) -> None:
    client, rows, headers, *_ = pilot_client
    own = rows[resource]
    label = {"sellers": "Nordlicht Haushalt (fiktiv)", "creators": "Creator Pilot (fiktiv)"}
    for row in rows.values():
        assert not set(CONTACT_FIELDS).intersection(row)
    for directory in DIRECTORIES:
        response = client.get(
            f"/v1/portal/{directory}", headers=headers[resource], params={"limit": 1}
        )
        assert response.status_code == 200
        expected = []
        if directory == resource:
            expected = [
                {
                    **own,
                    "id": str(own["id"]),
                    "label": label[resource],
                    "region": "Fiktive Testregion",
                    "data_source": "Fiktives Pilotbeispiel",
                    "status": "fiktiv",
                }
            ]
        assert response.json() == {"items": expected, "next_cursor": None}


@pytest.mark.parametrize("resource", DIRECTORIES)
def test_bound_identity_sees_only_its_related_records(pilot_client, resource: str) -> None:
    client, _, headers, flow, *_ = pilot_client
    for path, row_id in flow.items():
        response = client.get(path, headers=headers[resource], params={"limit": 1})
        assert response.status_code == 200
        expected = [str(row_id)]
        if resource == "creators" and path in {"/v1/portal/products", "/v1/portal/campaigns"}:
            expected = []
        page = response.json()
        assert [item["id"] for item in page["items"]] == expected
        assert page["next_cursor"] is None


@pytest.mark.parametrize(
    "pilot_client", [(), ("creators",)], ids=["no-binding", "foreign-binding-only"], indirect=True
)
def test_identity_without_own_binding_sees_no_rows(pilot_client) -> None:
    client, _, headers, *_ = pilot_client
    for path in READ_ROUTES:
        response = client.get(path, headers=headers["sellers"])
        assert response.status_code == 200
        assert response.json() == {"items": [], "next_cursor": None}


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_lists_reject_contact_fields(pilot_client, field: str) -> None:
    client, _, headers, *_ = pilot_client
    for resource in DIRECTORIES:
        for path in READ_ROUTES:
            response = client.get(path, headers=headers[resource], params={field: "Fiktiver Wert"})
            _assert_error(response, 400, "validation_error")


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_writes_reject_contact_fields(pilot_client, field: str) -> None:
    client, _, workloads, *_ = pilot_client
    for path in WRITE_ROUTES:
        headers = {**workloads["writer"], "Idempotency-Key": str(uuid.uuid4())}
        response = client.post(path, headers=headers, json={**WRITE_BODIES[path], field: "Fiktiv"})
        _assert_error(response, 400, "validation_error")
        response = client.post(
            path, headers=headers, params={field: "Fiktiv"}, json=WRITE_BODIES[path]
        )
        _assert_error(response, 400, "validation_error")


@pytest.fixture(params=("sqlite", "postgresql"))
def write_client(request: pytest.FixtureRequest) -> Iterator[tuple]:
    if request.param == "sqlite":
        client, rows, headers, own, engine, writer_id, controls, foreign = request.getfixturevalue(
            "pilot_client"
        )
        own_ids = {row["role"]: row["id"] for row in rows.values()}
        foreign_ids = {rows[key]["role"]: row_id for key, row_id in controls.items()}
        yield client, headers["writer"], engine, writer_id, own_ids, foreign_ids, own, foreign
        return

    client, _, writer, _, own_ids = request.getfixturevalue("portal_client")
    database = request.getfixturevalue("migrated")
    engine = create_engine(database, connect_args={"connect_timeout": 5})
    try:
        foreign_ids = _seed(engine)
        grant_scopes(engine, writer.identity_id, {"portal.admin"})
        with engine.begin() as connection:
            own = _seed_flow(connection, own_ids["seller"], own_ids["creator"])
            foreign = _seed_flow(connection, foreign_ids["seller"], foreign_ids["creator"])
        headers = _bearer(writer.key)
        yield client, headers, engine, writer.identity_id, own_ids, foreign_ids, own, foreign
    finally:
        engine.dispose()


def _write_body(path: str, flow: dict[str, uuid.UUID], creator_id: uuid.UUID) -> dict:
    references = {**flow, "/v1/portal/creators": creator_id}
    return {
        **WRITE_BODIES[path],
        **{field: str(references[parent]) for field, parent in WRITE_REFERENCES[path].items()},
    }


def _replace_binding(engine, identity_id, role=None, entry_id=None, *, clear_all=False) -> None:
    bindings = portal_directory_bindings
    remove = delete(bindings)
    if not clear_all:
        remove = remove.where(bindings.c.identity_id == identity_id)
    with engine.begin() as connection:
        connection.execute(remove)
        if role is not None:
            connection.execute(
                insert(bindings), {"identity_id": identity_id, "role": role, "entry_id": entry_id}
            )


def _write_counts(engine, path: str) -> tuple[int, int]:
    with engine.connect() as connection:
        return (
            connection.scalar(select(func.count()).select_from(WRITE_TABLES[path])),
            connection.scalar(select(func.count()).select_from(portal_idempotency_keys)),
        )


def _write_role(path: str) -> str:
    return "creator" if path in (INTEREST_LIST, SAMPLE_REQUEST_LIST, VIDEO_LINK_LIST) else "seller"


@pytest.mark.parametrize("path", WRITE_ROUTES)
@pytest.mark.parametrize(
    "case", ("no-binding", "foreign-binding-only", "idor", "unknown-id", "wrong-role")
)
def test_write_denials_leave_no_rows(write_client, path: str, case: str) -> None:
    client, headers, engine, writer_id, own_ids, foreign_ids, own, foreign = write_client
    role = _write_role(path)
    body = _write_body(path, own, own_ids["creator"])
    status = 403
    if case in ("no-binding", "foreign-binding-only"):
        _replace_binding(engine, writer_id, clear_all=case == "no-binding")
    elif case == "wrong-role":
        wrong_role = "seller" if role == "creator" else "creator"
        _replace_binding(engine, writer_id, wrong_role, own_ids[wrong_role])
    else:
        _replace_binding(engine, writer_id, role, own_ids[role])
        body = (
            _write_body(path, foreign, foreign_ids["creator"])
            if case == "idor"
            else WRITE_BODIES[path]
        )
        status = 404
    if path == INTEREST_LIST:
        status = 404
    before = _write_counts(engine, path)
    response = client.post(path, headers={**headers, "Idempotency-Key": "fiktiv-deny"}, json=body)
    code = "not_found" if status == 404 else "forbidden"
    _assert_error(response, status, code)
    message = "Nicht gefunden." if status == 404 else "Zugriff verweigert."
    assert response.json() == {"error": {"code": code, "message": message, "request_id": _KEPT}}
    assert _write_counts(engine, path) == before


@pytest.mark.parametrize("path", [path for path in WRITE_ROUTES if path != INTEREST_LIST])
def test_write_success_and_replay_require_current_binding(write_client, path: str) -> None:
    client, headers, engine, writer_id, own_ids, foreign_ids, own, foreign = write_client
    role = _write_role(path)
    if path == DECISION_LIST:
        pending = uuid.uuid4()
        with engine.begin() as connection:
            connection.execute(
                insert(portal_sample_requests),
                {"id": pending, "interest_id": own[INTEREST_LIST], "quantity": 1},
            )
        own[SAMPLE_REQUEST_LIST] = pending
    body = _write_body(path, own, own_ids["creator"])
    foreign_body = _write_body(path, foreign, foreign_ids["creator"])
    headers = {**headers, "Idempotency-Key": "fiktiv-replay"}
    _replace_binding(engine, writer_id, role, own_ids[role])
    before = _write_counts(engine, path)
    created = client.post(path, headers=headers, json=body)
    assert created.status_code == 201
    uuid.UUID(created.json()["id"])
    replay = client.post(path, headers=headers, json=body)
    assert replay.status_code == 201
    assert replay.json() == created.json()
    _assert_error(client.post(path, headers=headers, json=foreign_body), 404, "not_found")

    _replace_binding(engine, writer_id)
    for payload in (body, foreign_body):
        _assert_error(client.post(path, headers=headers, json=payload), 403, "forbidden")

    _replace_binding(engine, writer_id, role, foreign_ids[role])
    for payload in (body, foreign_body):
        _assert_error(client.post(path, headers=headers, json=payload), 404, "not_found")
    assert _write_counts(engine, path) == (before[0] + 1, before[1] + 1)


def test_interest_never_replays_a_legacy_success(write_client) -> None:
    client, headers, engine, writer_id, own_ids, _, own, _ = write_client
    body = _write_body(INTEREST_LIST, own, own_ids["creator"])
    key = "fiktives-altinteresse"
    operation = f"POST {INTEREST_LIST}"
    with engine.begin() as connection:
        connection.execute(
            insert(portal_idempotency_keys),
            {
                "id": uuid.uuid4(),
                "workload": writer_id,
                "operation": operation,
                "key": key,
                "request_hash": _request_hash(operation, InterestCreate.model_validate(body)),
                "response_status": 201,
                "response_body": {"id": str(own[INTEREST_LIST])},
            },
        )
    before = _write_counts(engine, INTEREST_LIST)
    headers = {**headers, "Idempotency-Key": key}
    for role in ("creator", "seller", None):
        _replace_binding(engine, writer_id, role, own_ids.get(role))
        for payload in (body, WRITE_BODIES[INTEREST_LIST]):
            response = client.post(INTEREST_LIST, headers=headers, json=payload)
            _assert_error(response, 404, "not_found")
    assert _write_counts(engine, INTEREST_LIST) == before
