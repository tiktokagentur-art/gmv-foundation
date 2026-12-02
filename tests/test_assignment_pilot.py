"""Assignment pilot HTTP and PostgreSQL acceptance tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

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
    _, outsider = credential("worker")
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
    assert claim(path).status_code == 409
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
    for operation in ("start", "renew", "release", "result"):
        extra = {"result": "test"} if operation == "result" else {}
        assert act(operation, 1, **extra).json()["error"]["code"] == "lease_expired"
    response = restarted.post(f"{path}/claim", headers=worker)
    assert response.status_code == 200
    assert response.json()["work_item"]["assignment"]["fencing_token"] == 2
    assert act("release", 1).json()["error"]["code"] == "fencing_rejected"
    assert act("start", 2).status_code == 200
    assert act("result", 2, result="fixture complete").status_code == 200
    assert restarted.get(path, headers=worker).json()["wip"] == 0
    with open_session(url) as session:
        events = (
            session.execute(
                text(
                    "SELECT operation FROM assignment_pilot_events WHERE item_id = :id ORDER BY id"
                ),
                {"id": item_ids[winner]},
            )
            .scalars()
            .all()
        )
    assert events == ["register", "claim", "start", "lease_expiry", "claim", "start", "result"]
