"""Portal T3 routes: workload auth, scopes, fictional flow, ErrorBody."""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.credentials import issue_credential, revoke_credential
from app.logging_config import REQUEST_ID_PATTERN
from app.main import create_app
from app.portal import reset_idempotency
from app.scopes import clear_scopes, grant_scopes

_KEPT = "123e4567-e89b-12d3-a456-426614174000"
FIKTIV_LEGAL = "platzhalter-bis-datenschutzpruefung"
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
READ_ROUTES = (
    "/v1/portal/creators",
    "/v1/portal/sellers",
    "/v1/portal/products",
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
    clear_scopes()
    reset_idempotency()
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    ids = _seed(engine)
    reader = issue_credential(kind="service")
    writer = issue_credential(kind="service")
    other = issue_credential(kind="worker")
    grant_scopes(reader.identity_id, {"portal.read"})
    grant_scopes(writer.identity_id, {"portal.write"})
    grant_scopes(other.identity_id, {"portal.admin"})
    application = create_app()
    try:
        with TestClient(application) as client:
            yield client, reader, writer, other, ids
    finally:
        revoke_credential(reader.credential_id)
        revoke_credential(writer.credential_id)
        revoke_credential(other.credential_id)
        with engine.begin() as connection:
            connection.execute(text("TRUNCATE " + ", ".join(reversed(PORTAL_TABLES)) + " CASCADE"))
        engine.dispose()
        clear_scopes()
        reset_idempotency()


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


@pytest.mark.parametrize("path", READ_ROUTES)
def test_read_routes_require_key_and_scope(portal_client, path: str) -> None:
    client, reader, writer, other, _ids = portal_client
    missing = client.get(path, headers={"X-Request-ID": _KEPT})
    _assert_error(missing, 401, "unauthorized")
    forbidden_write = client.get(path, headers=_bearer(writer.key))
    _assert_error(forbidden_write, 403, "forbidden")
    forbidden_admin = client.get(path, headers=_bearer(other.key))
    _assert_error(forbidden_admin, 403, "forbidden")
    ok = client.get(path, headers=_bearer(reader.key))
    assert ok.status_code == 200
    body = ok.json()
    assert set(body) == {"items", "next_cursor"}
    assert isinstance(body["items"], list)


@pytest.mark.parametrize("path", WRITE_ROUTES)
def test_write_routes_require_key_and_scope(portal_client, path: str) -> None:
    client, reader, writer, other, _ids = portal_client
    body = WRITE_BODIES[path]
    headers = {"X-Request-ID": _KEPT, "Idempotency-Key": str(uuid.uuid4())}
    missing = client.post(path, headers=headers, json=body)
    _assert_error(missing, 401, "unauthorized")
    forbidden_read = client.post(path, headers={**_bearer(reader.key), **headers}, json=body)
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
    client, reader, _writer, _other, ids = portal_client
    creators = client.get("/v1/portal/creators", headers=_bearer(reader.key)).json()
    sellers = client.get("/v1/portal/sellers", headers=_bearer(reader.key)).json()
    products = client.get("/v1/portal/products", headers=_bearer(reader.key)).json()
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


def test_fictional_core_flow_and_state_conflicts(portal_client) -> None:
    client, _reader, writer, _other, ids = portal_client
    campaign = _post(
        client,
        writer.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(ids["product"]),
            "video_format": "portrait",
            "sample_available": True,
        },
    )
    missing_product = _post(
        client,
        writer.key,
        "/v1/portal/campaigns",
        {
            "product_id": str(uuid.uuid4()),
            "video_format": "portrait",
            "sample_available": True,
        },
        expect=None,
    )
    _assert_error(missing_product, 404, "not_found")
    interest = _post(
        client,
        writer.key,
        "/v1/portal/interests",
        {"campaign_id": campaign, "creator_id": str(ids["creator"])},
    )
    request = _post(
        client,
        writer.key,
        "/v1/portal/sample-requests",
        {"interest_id": interest, "quantity": 1},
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
    again = _post(
        client,
        writer.key,
        "/v1/portal/decisions",
        {
            "sample_request_id": request,
            "outcome": "rejected",
            "reason": "Zweite fiktive Entscheidung.",
        },
        expect=None,
    )
    _assert_error(again, 409, "invalid_state")
    link = _post(
        client,
        writer.key,
        "/v1/portal/video-links",
        {
            "decision_id": decision,
            "video_url": "https://example.invalid/videos/faltkorb",
        },
    )
    _post(
        client,
        writer.key,
        "/v1/portal/feedback-items",
        {"video_link_id": link, "note": "Fiktives Feedback zur Darstellung im Hochformat."},
    )


def test_video_link_on_rejected_decision_is_conflict(portal_client) -> None:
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
    interest = _post(
        client,
        writer.key,
        "/v1/portal/interests",
        {"campaign_id": campaign, "creator_id": str(ids["creator"])},
    )
    request = _post(
        client,
        writer.key,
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
        writer.key,
        "/v1/portal/video-links",
        {
            "decision_id": rejected,
            "video_url": "https://example.invalid/videos/abgelehnt",
        },
        expect=None,
    )
    _assert_error(conflict, 409, "invalid_state")


def test_video_url_and_limit_validation(portal_client) -> None:
    client, reader, writer, _other, ids = portal_client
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
    interest = _post(
        client,
        writer.key,
        "/v1/portal/interests",
        {"campaign_id": campaign, "creator_id": str(ids["creator"])},
    )
    request = _post(
        client,
        writer.key,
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
        writer.key,
        "/v1/portal/video-links",
        {"decision_id": decision, "video_url": "https://example.com/not-fiktiv"},
        expect=None,
    )
    _assert_error(bad_url, 400, "validation_error")
    too_many = client.get(
        "/v1/portal/products",
        headers=_bearer(reader.key),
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
