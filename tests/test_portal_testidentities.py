"""Local acceptance tests for the two fictional portal identities."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from portal_testidentities import seed_testidentities
from sqlalchemy import create_engine, insert
from sqlalchemy.engine import Connection, make_url
from test_portal_routes import (
    READ_ROUTES,
    WRITE_BODIES,
    WRITE_ROUTES,
    _assert_error,
    _bearer,
    _truncate,
    grant_portal_read,
)
from test_portal_routes import migrated as migrated
from test_portal_routes import portal_client as portal_client

from app.credentials import issue_credential, revoke_credential
from app.db import (
    portal_campaigns,
    portal_creators,
    portal_decisions,
    portal_feedback_items,
    portal_interests,
    portal_products,
    portal_sample_requests,
    portal_sellers,
    portal_video_links,
)
from app.main import create_app
from app.portal import PortalDirectoryBinding

CONTACT_FIELDS = ("name", "email", "telefon", "adresse")
DIRECTORIES = {"sellers": portal_sellers, "creators": portal_creators}


@pytest.fixture
def database_url(database_url: str, monkeypatch: pytest.MonkeyPatch) -> str:
    url = make_url(database_url)
    connection_overrides = {"host", "hostaddr", "service"}
    if url.host not in {"127.0.0.1", "::1", "localhost"} or connection_overrides & url.query.keys():
        pytest.fail("Portal test identities require a local test database.")
    monkeypatch.delenv("PGHOSTADDR", raising=False)
    monkeypatch.delenv("PGSERVICE", raising=False)
    return database_url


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
def pilot_client(migrated: str) -> Iterator[tuple]:
    engine = create_engine(migrated, connect_args={"connect_timeout": 5})
    try:
        _truncate(engine)
        rows = seed_testidentities(engine)
        controls = {}
        with engine.begin() as connection:
            for resource, table in DIRECTORIES.items():
                other = {**rows[resource], "id": uuid.uuid4(), "label": "Kontrolle (fiktiv)"}
                connection.execute(insert(table), other)
                controls[resource] = other["id"]
            flow = _seed_flow(connection, rows["sellers"]["id"], rows["creators"]["id"])
            _seed_flow(connection, controls["sellers"], controls["creators"])
        app = create_app()
        bindings = {}
        headers = {}
        with ExitStack() as cleanup:
            for resource, row in rows.items():
                credential = issue_credential(
                    kind="service", expires_at=datetime.now(UTC) + timedelta(minutes=5)
                )
                cleanup.callback(revoke_credential, credential.credential_id)
                grant_portal_read(engine, credential.identity_id)
                bindings[credential.identity_id] = PortalDirectoryBinding(row["role"], row["id"])
                headers[resource] = _bearer(credential.key)
            assert len(bindings) == 2
            app.state.portal_directory_bindings = bindings
            with TestClient(app) as client:
                yield client, rows, headers, flow
    finally:
        _truncate(engine)
        engine.dispose()


@pytest.mark.parametrize("resource", DIRECTORIES)
def test_bound_identity_sees_only_its_directory_entry(pilot_client, resource: str) -> None:
    client, rows, headers, _ = pilot_client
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
    client, _, headers, flow = pilot_client
    for path, row_id in flow.items():
        response = client.get(path, headers=headers[resource], params={"limit": 1})
        assert response.status_code == 200
        expected = [str(row_id)]
        if resource == "creators" and path in {"/v1/portal/products", "/v1/portal/campaigns"}:
            expected = []
        page = response.json()
        assert [item["id"] for item in page["items"]] == expected
        assert page["next_cursor"] is None


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_lists_reject_contact_fields(pilot_client, field: str) -> None:
    client, _, headers, _ = pilot_client
    for role_headers in headers.values():
        for path in READ_ROUTES:
            response = client.get(path, headers=role_headers, params={field: "Fiktiver Wert"})
            _assert_error(response, 400, "validation_error")


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_writes_reject_contact_fields(portal_client, field: str) -> None:
    client, _, writer, _, _ = portal_client
    for path in WRITE_ROUTES:
        headers = _bearer(writer.key, {"Idempotency-Key": str(uuid.uuid4())})
        response = client.post(path, headers=headers, json={**WRITE_BODIES[path], field: "Fiktiv"})
        _assert_error(response, 400, "validation_error")
        response = client.post(
            path, headers=headers, params={field: "Fiktiv"}, json=WRITE_BODIES[path]
        )
        _assert_error(response, 400, "validation_error")
