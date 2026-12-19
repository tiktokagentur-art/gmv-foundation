"""Assignment pilot HTTP and PostgreSQL acceptance tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from app import assignment_pilot
from app.credentials import issue_credential
from app.db import open_session
from app.main import create_app

ROOT = "/v1/assignment-pilot/work-items"


def test_pilot_routes_are_opt_in(monkeypatch):
    monkeypatch.delenv("GMV_ASSIGNMENT_PILOT_ENABLED", raising=False)
    assert TestClient(create_app()).get(f"{ROOT}/{uuid4()}").status_code == 404


def test_pilot_persists_fences_and_serializes_wip(database_url, monkeypatch):
    command.upgrade(Config("alembic.ini"), "head")
    url = SecretStr(database_url)

    def credential(kind):
        identity = uuid4()
        issued = issue_credential(identity_id=identity, kind=kind)
        return identity, {"Authorization": f"Bearer {issued.key}"}

    operator_id, operator = credential("service")
    worker_id, worker = credential("worker")
    outsider_id, outsider = credential("worker")
    monkeypatch.setenv("GMV_ASSIGNMENT_PILOT_OPERATOR", str(operator_id))
    monkeypatch.setenv("GMV_ASSIGNMENT_PILOT_ENABLED", "1")
    client = TestClient(create_app())
    item_ids = [uuid4(), uuid4()]
    paths = [f"{ROOT}/{item_id}" for item_id in item_ids]
    mandate = {
        "decision_id": "fixture",
        "worker_id": str(worker_id),
        "base_sha": "a" * 40,
        "branch": "pilot/fixture",
        "scope": ["app/example.py"],
        "expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
    }
    assert client.put(paths[0], headers=worker, json=mandate).status_code == 403
    for path in paths:
        assert client.put(path, headers=operator, json=mandate).status_code == 200
    assert client.get(paths[0], headers=outsider).status_code == 403

    def claim(path):
        return client.post(f"{path}/claim", headers=worker)

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(claim, paths))
    assert sorted(response.status_code for response in responses) == [200, 409]
    winner = next(i for i, response in enumerate(responses) if response.status_code == 200)
    path = paths[winner]
    assert responses[winner].json()["work_item"]["assignment"]["fencing_token"] == 1
    before = client.get(path, headers=worker).json()["work_item"]
    assert claim(path).status_code == 409
    assert client.get(path, headers=worker).json()["work_item"] == before
    assert client.get(path, headers=worker).json()["mandate"]["scope"] == mandate["scope"]

    restarted = TestClient(create_app())
    assert restarted.get(path, headers=worker).json()["wip"] == 1

    def act(operation, token, **extra):
        return restarted.post(
            f"{path}/actions",
            headers=worker,
            json={"operation": operation, "fencing_token": token, **extra},
        )

    assert act("start", True).status_code == 400
    assert act("start", 1).status_code == 200
    with open_session(url) as session, session.begin():
        session.execute(
            text(
                "UPDATE assignment_pilot_items SET state = jsonb_set("
                "state, '{assignment,expires_at}',"
                "to_jsonb(clock_timestamp() - interval '1 second')) WHERE id = :id"
            ),
            {"id": item_ids[winner]},
        )
    before = restarted.get(path, headers=worker).json()["work_item"]
    denied_request_ids = []
    for operation in ("start", "renew", "release", "result"):
        extra = {"result": "test"} if operation == "result" else {}
        denied = act(operation, 1, **extra)
        assert denied.status_code == 409
        assert denied.json()["error"]["code"] == "lease_expired"
        denied_request_ids.append(denied.headers["x-request-id"])
        assert restarted.get(path, headers=worker).json()["work_item"] == before
    response = restarted.post(f"{path}/claim", headers=worker)
    assert response.status_code == 200
    assert response.json()["work_item"]["assignment"]["fencing_token"] == 2
    before = response.json()["work_item"]
    assert act("release", 1).json()["error"]["code"] == "fencing_rejected"
    assert restarted.get(path, headers=worker).json()["work_item"] == before
    assert act("start", 2).status_code == 200
    assert act("result", 2, result="fixture complete").status_code == 200
    assert restarted.get(path, headers=worker).json()["wip"] == 0
    loser = 1 - winner
    before = restarted.get(paths[loser], headers=worker).json()["work_item"]
    outsider_denial = restarted.post(f"{paths[loser]}/claim", headers=outsider)
    assert outsider_denial.status_code == 403
    assert restarted.get(paths[loser], headers=worker).json()["work_item"] == before
    with open_session(url) as session, session.begin():
        session.execute(
            text(
                "UPDATE assignment_pilot_items SET mandate = jsonb_set("
                "mandate, '{expires_at}',"
                "to_jsonb(clock_timestamp() - interval '1 second')) WHERE id = :id"
            ),
            {"id": item_ids[loser]},
        )
    before = restarted.get(paths[loser], headers=worker).json()["work_item"]
    assert claim(paths[loser]).status_code == 403
    assert restarted.get(paths[loser], headers=worker).json()["work_item"] == before

    # Read in a new DB session, after recreating the app. A rolled-back INSERT is not evidence.
    after_restart = TestClient(create_app())
    assert after_restart.get(path, headers=worker).json()["wip"] == 0

    def audit(session, item_id):
        return session.execute(
            text(
                "SELECT operation, actor_id, details FROM assignment_pilot_events"
                " WHERE item_id = :id ORDER BY id"
            ),
            {"id": item_id},
        ).all()

    with open_session(url) as session:
        events = audit(session, item_ids[winner])
        other_events = audit(session, item_ids[loser])

    assert [event.operation for event in events] == [
        "register", "claim", "deny", "start", "deny", "deny", "deny", "deny",
        "lease_expiry", "claim", "deny", "start", "result",
    ]
    assert [event.operation for event in other_events] == ["register", "deny", "deny", "deny"]
    denials = [event for event in events if event.operation == "deny"]
    assert [event.details["reason"] for event in denials] == [
        "wip_limit", *["lease_expired"] * 4, "fencing_rejected",
    ]
    assert [event.details["attempted_operation"] for event in denials] == [
        "claim", "start", "renew", "release", "result", "release",
    ]
    assert [event.details["request_id"] for event in denials[1:5]] == denied_request_ids
    assert all(event.actor_id == worker_id for event in denials)
    assert all(
        set(event.details) == {"attempted_operation", "reason", "request_id"}
        for event in denials
    )
    assert [event.details["reason"] for event in other_events[1:]] == [
        "wip_limit", "wrong_principal", "mandate_expired",
    ]

    assert other_events[2].actor_id == outsider_id
    assert other_events[2].details["request_id"] == outsider_denial.headers["x-request-id"]

    original_event = assignment_pilot._event

    def fail_after_insert(*args, **kwargs):
        original_event(*args, **kwargs)
        raise RuntimeError("synthetic audit write failure")

    with monkeypatch.context() as fault:
        fault.setattr(assignment_pilot, "_event", fail_after_insert)
        assert claim(paths[loser]).status_code == 500
    assert restarted.get(paths[loser], headers=worker).json()["work_item"] == before
    with open_session(url) as session:
        assert audit(session, item_ids[loser]) == other_events
