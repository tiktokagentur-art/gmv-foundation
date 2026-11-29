"""Local acceptance tests for the two fictional portal identities."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from portal_testidentities import seed_testidentities
from sqlalchemy import create_engine, insert
from sqlalchemy.engine import URL, Connection
from sqlalchemy.orm import Session
from test_portal_routes import (
    _KEPT,
    READ_ROUTES,
    WRITE_BODIES,
    WRITE_ROUTES,
    _assert_error,
)

from app.auth import require_workload_credential
from app.credentials import WorkloadSubject
from app.db import (
    Base,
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
from app.portal import portal_directory_bindings

CONTACT_FIELDS = ("name", "email", "telefon", "adresse")
DIRECTORIES = {"sellers": portal_sellers, "creators": portal_creators}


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
    subjects = {
        resource: WorkloadSubject(uuid.uuid4(), "service", uuid.uuid4())
        for resource in (*DIRECTORIES, "writer")
    }
    scopes = {
        subject.identity_id: frozenset({"portal.write" if resource == "writer" else "portal.read"})
        for resource, subject in subjects.items()
    }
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
        rows = seed_testidentities(engine)
        controls = {}
        with engine.begin() as connection:
            for resource, table in DIRECTORIES.items():
                other = {**rows[resource], "id": uuid.uuid4(), "label": "Kontrolle (fiktiv)"}
                connection.execute(insert(table), other)
                controls[resource] = other["id"]
            flow = _seed_flow(connection, rows["sellers"]["id"], rows["creators"]["id"])
            _seed_flow(connection, controls["sellers"], controls["creators"])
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
            yield client, rows, headers, flow
    finally:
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


@pytest.mark.parametrize(
    "pilot_client", [(), ("creators",)], ids=["no-binding", "foreign-binding-only"], indirect=True
)
def test_identity_without_own_binding_sees_no_rows(pilot_client) -> None:
    client, _, headers, _ = pilot_client
    for path in READ_ROUTES:
        response = client.get(path, headers=headers["sellers"])
        assert response.status_code == 200
        assert response.json() == {"items": [], "next_cursor": None}


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_lists_reject_contact_fields(pilot_client, field: str) -> None:
    client, _, headers, _ = pilot_client
    for resource in DIRECTORIES:
        for path in READ_ROUTES:
            response = client.get(path, headers=headers[resource], params={field: "Fiktiver Wert"})
            _assert_error(response, 400, "validation_error")


@pytest.mark.parametrize("field", CONTACT_FIELDS)
def test_writes_reject_contact_fields(pilot_client, field: str) -> None:
    client, _, workloads, _ = pilot_client
    for path in WRITE_ROUTES:
        headers = {**workloads["writer"], "Idempotency-Key": str(uuid.uuid4())}
        response = client.post(path, headers=headers, json={**WRITE_BODIES[path], field: "Fiktiv"})
        _assert_error(response, 400, "validation_error")
        response = client.post(
            path, headers=headers, params={field: "Fiktiv"}, json=WRITE_BODIES[path]
        )
        _assert_error(response, 400, "validation_error")
