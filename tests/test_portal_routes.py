"""Portal T3 routes: workload auth, scopes, fictional flow, ErrorBody."""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, insert, text

from app.credentials import IssuedCredential, issue_credential, revoke_credential
from app.db import portal_interests
from app.logging_config import REQUEST_ID_PATTERN
from app.main import create_app
from app.portal import portal_directory_bindings

_KEPT = "123e4567-e89b-12d3-a456-426614174000"
FIKTIV_LEGAL = "platzhalter-bis-datenschutzpruefung"
ACCESS_TABLES = ("portal_idempotency_keys", "portal_workload_scopes", "portal_directory_bindings")
PORTAL_TABLES = (
    "portal_feedback_items",
    "portal_video_links",
    "portal_decisions",
    "portal_sample_requests",
    "portal_interests",
    "portal_campaigns",
    "portal_products",
    "portal_sellers",
    "portal_creators",
)
CAMPAIGN_LIST = "/v1/portal/campaigns"
INTEREST_LIST = "/v1/portal/interests"
SAMPLE_REQUEST_LIST = "/v1/portal/sample-requests"
DECISION_LIST = "/v1/portal/decisions"
VIDEO_LINK_LIST = "/v1/portal/video-links"
FEEDBACK_ITEM_LIST = "/v1/portal/feedback-items"
FLOW_READ_ROUTES = (
    CAMPAIGN_LIST,
    INTEREST_LIST,
    SAMPLE_REQUEST_LIST,
    DECISION_LIST,
    VIDEO_LINK_LIST,
    FEEDBACK_ITEM_LIST,
)
READ_ROUTES = (
    "/v1/portal/creators",
    "/v1/portal/sellers",
    "/v1/portal/products",
    *FLOW_READ_ROUTES,
)
WRITE_ROUTES = (
    "/v1/portal/campaigns",
    "/v1/portal/interests",
    "/v1/portal/sample-requests",
    "/v1/portal/decisions",
    "/v1/portal/video-links",
    "/v1/portal/feedback-items",
)
WRITE_BODIES = {
    "/v1/portal/campaigns": {
        "product_id": str(uuid.uuid4()),
        "video_format": "portrait",
        "sample_available": True,
    },
    "/v1/portal/interests": {
        "campaign_id": str(uuid.uuid4()),
        "creator_id": str(uuid.uuid4()),
    },
    "/v1/portal/sample-requests": {"interest_id": str(uuid.uuid4()), "quantity": 1},
    "/v1/portal/decisions": {
        "sample_request_id": str(uuid.uuid4()),
        "outcome": "approved",
        "reason": "Fiktive Begründung.",
    },
    "/v1/portal/video-links": {
        "decision_id": str(uuid.uuid4()),
        "video_url": "https://example.invalid/videos/faltkorb",
    },
    "/v1/portal/feedback-items": {
        "video_link_id": str(uuid.uuid4()),
        "note": "Fiktives Feedback zur Darstellung.",
    },
}


@pytest.fixture
def migrated(database_url: str) -> str:
    command.upgrade(Config("alembic.ini"), "head")
    return database_url


@pytest.fixture
def portal_client(migrated: str) -> Iterator[tuple]:
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    _truncate(engine)
    ids = _seed(engine)
    readers = {role: issue_credential(kind="service") for role in ("seller", "creator")}
    writer = issue_credential(kind="service")
    other = issue_credential(kind="worker")
    try:
        for reader in readers.values():
            grant_portal_read(engine, reader.identity_id)
        with engine.begin() as connection:
            connection.execute(
                portal_directory_bindings.insert(),
                [
                    {"identity_id": credential.identity_id, "role": role, "entry_id": ids[role]}
                    for role, credential in (*readers.items(), ("seller", writer))
                ],
            )
        grant_scopes(engine, writer.identity_id, {"portal.write"})
        grant_scopes(engine, other.identity_id, {"portal.admin"})
        with TestClient(create_app()) as client:
            yield client, readers, writer, other, ids
    finally:
        for reader in readers.values():
            revoke_credential(reader.credential_id)
        revoke_credential(writer.credential_id)
        revoke_credential(other.credential_id)
        _truncate(engine)
        engine.dispose()


@pytest.fixture
def second_writer(
    portal_client, migrated: str, request: pytest.FixtureRequest
) -> Iterator[IssuedCredential]:
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    role = getattr(request, "param", "creator")
    ids = portal_client[-1]
    try:
        credential = issue_credential(kind="service")
        try:
            grant_scopes(engine, credential.identity_id, {"portal.write"})
            with engine.begin() as connection:
                connection.execute(
                    portal_directory_bindings.insert(),
                    {"identity_id": credential.identity_id, "role": role, "entry_id": ids[role]},
                )
            yield credential
        finally:
            revoke_credential(credential.credential_id)
    finally:
        engine.dispose()


def _truncate(engine) -> None:
    tables = (*ACCESS_TABLES, *PORTAL_TABLES)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE " + ", ".join(tables) + " CASCADE"))


def grant_scopes(engine, identity_id: uuid.UUID, scopes: set[str]) -> None:
    """Test-only helper: grant scopes to a fictional test identity.

    Production code only reads ``portal_workload_scopes``. No migration and no seed
    grants anything, and this helper lives in tests/ on purpose.
    """
    with engine.begin() as connection:
        for scope in sorted(scopes):
            connection.execute(
                text("INSERT INTO portal_workload_scopes (identity_id, scope) VALUES (:i, :s)"),
                {"i": identity_id, "s": scope},
            )


def grant_portal_read(engine, identity_id: uuid.UUID) -> None:
    grant_scopes(engine, identity_id, {"portal.read"})


def _seed(engine) -> dict[str, uuid.UUID]:
    ids = {name: uuid.uuid4() for name in ("seller", "creator", "product")}
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO portal_sellers "
                "(id, role, label, region, data_source, legal_basis, status) "
                "VALUES (:id, 'seller', :label, :region, :data_source, :legal_basis, 'fiktiv')"
            ),
            {
                "id": ids["seller"],
                "label": "Nordlicht Haushalt (fiktiv)",
                "region": "Fiktive Testregion Nord",
                "data_source": "Fiktives Pilotbeispiel",
                "legal_basis": FIKTIV_LEGAL,
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_creators "
                "(id, role, label, region, data_source, legal_basis, status) "
                "VALUES (:id, 'creator', :label, :region, :data_source, :legal_basis, 'fiktiv')"
            ),
            {
                "id": ids["creator"],
                "label": "Rolle Creator Elbe",
                "region": "Fiktive Testregion Nord",
                "data_source": "Fiktives Pilotbeispiel",
                "legal_basis": FIKTIV_LEGAL,
            },
        )
        connection.execute(
            text(
                "INSERT INTO portal_products (id, seller_id, label) "
                "VALUES (:id, :seller_id, :label)"
            ),
            {
                "id": ids["product"],
                "seller_id": ids["seller"],
                "label": "Fiktiver Faltkorb",
            },
        )
    return ids


def _seed_interest(migrated: str, campaign: str, creator_id: uuid.UUID) -> str:
    interest_id = uuid.uuid4()
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    try:
        with engine.begin() as connection:
            connection.execute(
                insert(portal_interests),
                {"id": interest_id, "campaign_id": uuid.UUID(campaign), "creator_id": creator_id},
            )
    finally:
        engine.dispose()
    return str(interest_id)


def _bearer(key: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {key}", "X-Request-ID": _KEPT}
    if extra:
        headers.update(extra)
    return headers


def _assert_error(response, status: int, code: str) -> None:
    assert response.status_code == status
    assert response.headers.get_list("x-request-id") == [_KEPT]
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "request_id"}
    assert body["error"]["code"] == code
    assert body["error"]["request_id"] == _KEPT
    assert REQUEST_ID_PATTERN.fullmatch(body["error"]["request_id"])
    assert body["error"]["message"]
    assert "gmv_wk_" not in response.text


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", path) for path in READ_ROUTES] + [("POST", path) for path in WRITE_ROUTES],
)
def test_portal_routes_require_key(method: str, path: str) -> None:
    headers = {"X-Request-ID": _KEPT, "Idempotency-Key": str(uuid.uuid4())}
    with TestClient(create_app()) as client:
        missing = client.request(method, path, headers=headers, json=WRITE_BODIES.get(path))
    _assert_error(missing, 401, "unauthorized")


@pytest.mark.parametrize("path", READ_ROUTES)
def test_read_routes_require_scope(portal_client, path: str) -> None:
    client, readers, writer, other, _ids = portal_client
    forbidden_write = client.get(path, headers=_bearer(writer.key))
    _assert_error(forbidden_write, 403, "forbidden")
    forbidden_admin = client.get(path, headers=_bearer(other.key))
    _assert_error(forbidden_admin, 403, "forbidden")
    role = "creator" if path == "/v1/portal/creators" else "seller"
    ok = client.get(path, headers=_bearer(readers[role].key))
    assert ok.status_code == 200
    body = ok.json()
    assert set(body) == {"items", "next_cursor"}
    assert isinstance(body["items"], list)


@pytest.mark.parametrize("path", FLOW_READ_ROUTES)
def test_flow_lists_are_empty_before_creating_entries(portal_client, path: str) -> None:
    client, readers, _writer, _other, _ids = portal_client
    response = client.get(path, headers=_bearer(readers["seller"].key))
    assert response.status_code == 200
    assert response.json() == {"items": [], "next_cursor": None}


@pytest.mark.parametrize("path", FLOW_READ_ROUTES)
@pytest.mark.parametrize("params", [{"cursor": "kein-uuid"}, {"limit": 0}, {"limit": 101}])
def test_flow_lists_reject_invalid_pagination(portal_client, path: str, params: dict) -> None:
    client, readers, _writer, _other, _ids = portal_client
    response = client.get(path, params=params, headers=_bearer(readers["seller"].key))
    _assert_error(response, 400, "validation_error")


@pytest.mark.parametrize("path", WRITE_ROUTES)
def test_write_routes_require_scope(portal_client, path: str) -> None:
    client, readers, writer, other, _ids = portal_client
    body = WRITE_BODIES[path]
    headers = {"X-Request-ID": _KEPT, "Idempotency-Key": str(uuid.uuid4())}
    forbidden_read = client.post(
        path, headers={**_bearer(readers["seller"].key), **headers}, json=body
    )
    _assert_error(forbidden_read, 403, "forbidden")
    forbidden_admin = client.post(path, headers={**_bearer(other.key), **headers}, json=body)
    _assert_error(forbidden_admin, 403, "forbidden")


@pytest.mark.parametrize("path", WRITE_ROUTES)
def test_write_routes_reject_invalid_input(portal_client, path: str) -> None:
    client, _reader, writer, _other, _ids = portal_client
    missing_key = client.post(path, headers=_bearer(writer.key), json=WRITE_BODIES[path])
    _assert_error(missing_key, 400, "validation_error")
    invalid = client.post(
        path,
        headers=_bearer(writer.key, {"Idempotency-Key": str(uuid.uuid4())}),
        json={},
    )
    _assert_error(invalid, 400, "validation_error")


def test_catalog_lists_fictional_entries(portal_client) -> None:
    client, readers, _writer, _other, ids = portal_client
    seller_headers = _bearer(readers["seller"].key)
    creators = client.get("/v1/portal/creators", headers=_bearer(readers["creator"].key)).json()
    sellers = client.get("/v1/portal/sellers", headers=seller_headers).json()
    products = client.get("/v1/portal/products", headers=seller_headers).json()
    assert creators["next_cursor"] is None
    assert sellers["next_cursor"] is None
    assert products["next_cursor"] is None
    assert creators["items"][0]["id"] == str(ids["creator"])
    assert creators["items"][0]["role"] == "creator"
    assert sellers["items"][0]["id"] == str(ids["seller"])
    assert sellers["items"][0]["role"] == "seller"
    assert products["items"][0] == {
        "id": str(ids["product"]),
        "seller_id": str(ids["seller"]),
        "label": "Fiktiver Faltkorb",
    }


def test_fictional_core_flow_and_state_conflicts(
    portal_client, second_writer, migrated: str
) -> None:
    client, readers, seller, _other, ids = portal_client
    creator = second_writer
    assert seller.identity_id != creator.identity_id
    campaign = _post(
        client,
        seller.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(ids["product"]),
            "video_format": "portrait",
            "sample_available": True,
        },
    )
    missing_product = _post(
        client,
        seller.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(uuid.uuid4()),
            "video_format": "portrait",
            "sample_available": True,
        },
        expect=None,
    )
    _assert_error(missing_product, 404, "not_found")
    closed_interest = _post(
        client,
        creator.key,
        "/v1/portal/interests",
        {"campaign_id": campaign, "creator_id": str(ids["creator"])},
        expect=None,
    )
    _assert_error(closed_interest, 404, "not_found")
    interest = _seed_interest(migrated, campaign, ids["creator"])
    request = _post(
        client,
        creator.key,
        "/v1/portal/sample-requests",
        {"interest_id": interest, "quantity": 1},
    )
    headers = _bearer(readers["seller"].key)
    campaigns = client.get(CAMPAIGN_LIST, headers=headers)
    assert campaigns.status_code == 200
    assert campaigns.json() == {
        "items": [
            {
                "id": campaign,
                "product_id": str(ids["product"]),
                "video_format": "portrait",
                "sample_available": True,
            }
        ],
        "next_cursor": None,
    }
    expected_request = {
        "id": request,
        "interest_id": interest,
        "quantity": 1,
        "campaign_id": campaign,
        "product_id": str(ids["product"]),
        "decision_id": None,
    }
    requests = client.get(SAMPLE_REQUEST_LIST, headers=headers)
    assert requests.status_code == 200
    assert requests.json() == {"items": [expected_request], "next_cursor": None}
    decision = _post(
        client,
        seller.key,
        "/v1/portal/decisions",
        {
            "sample_request_id": request,
            "outcome": "approved",
            "reason": "Fiktives Muster ist verfuegbar.",
        },
    )
    requests = client.get(SAMPLE_REQUEST_LIST, headers=headers)
    assert requests.status_code == 200
    assert requests.json() == {
        "items": [{**expected_request, "decision_id": decision}],
        "next_cursor": None,
    }
    decisions = client.get(DECISION_LIST, headers=headers)
    assert decisions.status_code == 200
    assert decisions.json() == {
        "items": [
            {
                "id": decision,
                "sample_request_id": request,
                "outcome": "approved",
                "reason": "Fiktives Muster ist verfuegbar.",
                "interest_id": interest,
                "campaign_id": campaign,
                "product_id": str(ids["product"]),
            }
        ],
        "next_cursor": None,
    }
    for path, cursor in (
        (CAMPAIGN_LIST, campaign),
        (SAMPLE_REQUEST_LIST, request),
        (DECISION_LIST, decision),
    ):
        after = client.get(path, params={"cursor": cursor, "limit": 1}, headers=headers)
        assert after.status_code == 200
        assert after.json() == {"items": [], "next_cursor": None}
    again = _post(
        client,
        seller.key,
        "/v1/portal/decisions",
        {
            "sample_request_id": request,
            "outcome": "rejected",
            "reason": "Zweite fiktive Entscheidung.",
        },
        expect=None,
    )
    _assert_error(again, 409, "invalid_state")
    video_url = "https://example.invalid/videos/faltkorb"
    link = _post(
        client,
        creator.key,
        "/v1/portal/video-links",
        {"decision_id": decision, "video_url": video_url},
    )
    note = "Fiktives Feedback zur Darstellung im Hochformat."
    feedback = _post(
        client,
        seller.key,
        "/v1/portal/feedback-items",
        {"video_link_id": link, "note": note},
    )
    campaign_fields = {"campaign_id": campaign, "product_id": str(ids["product"])}
    for path, item in (
        (INTEREST_LIST, {"id": interest, "creator_id": str(ids["creator"]), **campaign_fields}),
        (
            VIDEO_LINK_LIST,
            {
                "id": link,
                "decision_id": decision,
                "video_url": video_url,
                "sample_request_id": request,
                **campaign_fields,
            },
        ),
        (
            FEEDBACK_ITEM_LIST,
            {
                "id": feedback,
                "video_link_id": link,
                "note": note,
                "decision_id": decision,
                **campaign_fields,
            },
        ),
    ):
        page = client.get(path, params={"limit": 1}, headers=headers)
        assert page.status_code == 200
        assert page.json() == {"items": [item], "next_cursor": None}
        after = client.get(path, params={"cursor": item["id"], "limit": 1}, headers=headers)
        assert after.status_code == 200
        assert after.json() == {"items": [], "next_cursor": None}


def test_video_link_on_rejected_decision_is_conflict(
    portal_client, second_writer, migrated: str
) -> None:
    client, _reader, writer, _other, ids = portal_client
    campaign = _post(
        client,
        writer.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(ids["product"]),
            "video_format": "square",
            "sample_available": False,
        },
    )
    interest = _seed_interest(migrated, campaign, ids["creator"])
    request = _post(
        client,
        second_writer.key,
        "/v1/portal/sample-requests",
        {"interest_id": interest, "quantity": 1},
    )
    rejected = _post(
        client,
        writer.key,
        "/v1/portal/decisions",
        {
            "sample_request_id": request,
            "outcome": "rejected",
            "reason": "Fiktives Muster ist nicht verfuegbar.",
        },
    )
    conflict = _post(
        client,
        second_writer.key,
        "/v1/portal/video-links",
        {
            "decision_id": rejected,
            "video_url": "https://example.invalid/videos/abgelehnt",
        },
        expect=None,
    )
    _assert_error(conflict, 409, "invalid_state")


def test_video_url_and_limit_validation(portal_client, second_writer, migrated: str) -> None:
    client, readers, writer, _other, ids = portal_client
    campaign = _post(
        client,
        writer.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(ids["product"]),
            "video_format": "landscape",
            "sample_available": True,
        },
    )
    interest = _seed_interest(migrated, campaign, ids["creator"])
    request = _post(
        client,
        second_writer.key,
        "/v1/portal/sample-requests",
        {"interest_id": interest, "quantity": 2},
    )
    decision = _post(
        client,
        writer.key,
        "/v1/portal/decisions",
        {
            "sample_request_id": request,
            "outcome": "approved",
            "reason": "Fiktives Muster ist verfuegbar.",
        },
    )
    bad_url = _post(
        client,
        second_writer.key,
        "/v1/portal/video-links",
        {"decision_id": decision, "video_url": "https://example.invalid.example/not-fiktiv"},
        expect=None,
    )
    _assert_error(bad_url, 400, "validation_error")
    too_many = client.get(
        "/v1/portal/products",
        headers=_bearer(readers["seller"].key),
        params={"limit": 101},
    )
    _assert_error(too_many, 400, "validation_error")


def test_idempotent_campaign_replay(portal_client) -> None:
    client, _reader, writer, _other, ids = portal_client
    key = str(uuid.uuid4())
    body = {
        "product_id": str(ids["product"]),
        "video_format": "portrait",
        "sample_available": True,
    }
    first = _post(client, writer.key, "/v1/portal/campaigns", body, idempotency=key)
    second = _post(client, writer.key, "/v1/portal/campaigns", body, idempotency=key)
    assert first == second
    conflict = _post(
        client,
        writer.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(ids["product"]),
            "video_format": "square",
            "sample_available": True,
        },
        idempotency=key,
        expect=None,
    )
    _assert_error(conflict, 409, "idempotency_conflict")


def test_replay_survives_a_new_app_instance_via_database(portal_client, migrated: str) -> None:
    client, _reader, writer, _other, ids = portal_client
    key = str(uuid.uuid4())
    body = {
        "product_id": str(ids["product"]),
        "video_format": "portrait",
        "sample_available": True,
    }
    first = _post(client, writer.key, "/v1/portal/campaigns", body, idempotency=key)
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            stored = connection.execute(
                text(
                    "SELECT request_hash, response_status, response_body "
                    "FROM portal_idempotency_keys WHERE workload = :w AND key = :k"
                ),
                {"w": writer.identity_id, "k": key},
            ).one()
        assert len(stored.request_hash) == 64
        assert stored.response_status == 201
        assert stored.response_body == {"id": first}
        with TestClient(create_app()) as fresh:
            replay = _post(fresh, writer.key, "/v1/portal/campaigns", body, idempotency=key)
            assert replay == first
            changed = _post(
                fresh,
                writer.key,
                "/v1/portal/campaigns",
                {**body, "video_format": "square"},
                idempotency=key,
                expect=None,
            )
            _assert_error(changed, 409, "idempotency_conflict")
        with engine.connect() as connection:
            campaigns = connection.execute(text("SELECT count(*) FROM portal_campaigns")).scalar()
            keys = connection.execute(
                text("SELECT count(*) FROM portal_idempotency_keys WHERE key = :k"), {"k": key}
            ).scalar()
        assert campaigns == 1
        assert keys == 1
    finally:
        engine.dispose()


@pytest.mark.parametrize("second_writer", ["seller"], indirect=True)
def test_idempotency_key_is_scoped_per_workload(portal_client, second_writer) -> None:
    client, _reader, writer, _other, ids = portal_client
    key = str(uuid.uuid4())
    body = {
        "product_id": str(ids["product"]),
        "video_format": "portrait",
        "sample_available": True,
    }
    mine = _post(client, writer.key, "/v1/portal/campaigns", body, idempotency=key)
    theirs = _post(client, second_writer.key, "/v1/portal/campaigns", body, idempotency=key)
    assert mine != theirs


def test_failed_write_is_not_stored_and_can_be_retried(portal_client, migrated: str) -> None:
    client, _reader, writer, _other, ids = portal_client
    key = str(uuid.uuid4())
    missing = {
        "product_id": str(uuid.uuid4()),
        "video_format": "portrait",
        "sample_available": True,
    }
    response = _post(
        client, writer.key, "/v1/portal/campaigns", missing, idempotency=key, expect=None
    )
    _assert_error(response, 404, "not_found")
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            stored = connection.execute(
                text("SELECT count(*) FROM portal_idempotency_keys WHERE key = :k"), {"k": key}
            ).scalar()
        assert stored == 0
    finally:
        engine.dispose()
    _post(
        client,
        writer.key,
        CAMPAIGN_LIST,
        {**missing, "product_id": str(ids["product"])},
        idempotency=key,
    )


def test_sample_quantity_beyond_integer_range_is_validation_error(portal_client) -> None:
    client, _reader, writer, _other, _ids = portal_client
    path = "/v1/portal/sample-requests"
    for quantity in (2147483648, 10**20):
        response = client.post(
            path,
            headers=_bearer(writer.key, {"Idempotency-Key": str(uuid.uuid4())}),
            json={"interest_id": str(uuid.uuid4()), "quantity": quantity},
        )
        _assert_error(response, 400, "validation_error")


def test_workload_without_scopes_is_denied(portal_client) -> None:
    client, _reader, _writer, _other, _ids = portal_client
    bare = issue_credential(kind="worker")
    try:
        for path in READ_ROUTES:
            _assert_error(client.get(path, headers=_bearer(bare.key)), 403, "forbidden")
        for path in WRITE_ROUTES:
            headers = _bearer(bare.key, {"Idempotency-Key": str(uuid.uuid4())})
            response = client.post(path, headers=headers, json=WRITE_BODIES[path])
            _assert_error(response, 403, "forbidden")
    finally:
        revoke_credential(bare.credential_id)


def test_cursor_pagination_walks_all_pages(portal_client, migrated: str) -> None:
    client, readers, _writer, _other, ids = portal_client
    reader = readers["seller"]
    product_ids = [ids["product"], *(uuid.uuid4() for _ in range(4))]
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    try:
        with engine.begin() as connection:
            for index, product_id in enumerate(product_ids[1:]):
                connection.execute(
                    text(
                        "INSERT INTO portal_products (id, seller_id, label) "
                        "VALUES (:id, :seller_id, :label)"
                    ),
                    {
                        "id": product_id,
                        "seller_id": ids["seller"],
                        "label": f"Fiktives Produkt {index}",
                    },
                )
    finally:
        engine.dispose()
    path = "/v1/portal/products"
    first = client.get(path, params={"limit": 2}, headers=_bearer(reader.key)).json()
    assert len(first["items"]) == 2
    assert first["next_cursor"] == first["items"][-1]["id"]
    second = client.get(
        path, params={"limit": 2, "cursor": first["next_cursor"]}, headers=_bearer(reader.key)
    ).json()
    assert len(second["items"]) == 2
    assert second["next_cursor"] == second["items"][-1]["id"]
    third = client.get(
        path, params={"limit": 2, "cursor": second["next_cursor"]}, headers=_bearer(reader.key)
    ).json()
    assert len(third["items"]) == 1
    assert third["next_cursor"] is None
    walked = [item["id"] for page in (first, second, third) for item in page["items"]]
    assert walked == sorted(map(str, product_ids))
    exact = client.get(path, params={"limit": 5}, headers=_bearer(reader.key)).json()
    assert len(exact["items"]) == 5
    assert exact["next_cursor"] is None
    bad = client.get(path, params={"cursor": "kein-uuid"}, headers=_bearer(reader.key))
    _assert_error(bad, 400, "validation_error")


def test_health_and_ready_stay_public(portal_client, migrated: str) -> None:
    client, _reader, _writer, _other, _ids = portal_client
    health = client.get("/health")
    ready = client.get("/ready")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert ready.status_code == 200
    assert ready.json() == {"status": "ok"}


def _post(client, key: str, path: str, body: dict, *, idempotency: str | None = None, expect=201):
    headers = _bearer(key, {"Idempotency-Key": idempotency or str(uuid.uuid4())})
    response = client.post(path, headers=headers, json=body)
    if expect is None:
        return response
    assert response.status_code == expect, response.text
    payload = response.json()
    assert set(payload) == {"id"}
    uuid.UUID(payload["id"])
    return payload["id"]
