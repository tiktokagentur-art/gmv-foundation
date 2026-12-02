"""Opt-in Control Plane assignment pilot, backed by one PostgreSQL writer lock."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import PurePosixPath
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt, field_validator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import require_workload_credential
from app.config import database_url
from app.credentials import WorkloadSubject
from app.db import open_session
from app.domain.assignment_authority import (
    Assignment,
    AssignmentAuthority,
    AssignmentStatus,
    WorkerPrincipal,
    WorkItemState,
)
from app.lifecycle import WorkItemStatus

router = APIRouter(prefix="/v1/assignment-pilot")
Subject = Annotated[WorkloadSubject, Depends(require_workload_credential)]
LEASE_DURATION = timedelta(seconds=60)
WIP_LIMIT = 1


class Mandate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str = Field(min_length=1, max_length=128)
    worker_id: UUID
    base_sha: str = Field(pattern=r"^[a-f0-9]{40}$")
    branch: str = Field(pattern=r"^pilot/[a-z0-9][a-z0-9_-]{0,80}$")
    scope: list[str] = Field(min_length=1, max_length=32)
    expires_at: AwareDatetime

    @field_validator("scope")
    @classmethod
    def exact_paths(cls, paths: list[str]) -> list[str]:
        for raw in paths:
            path = PurePosixPath(raw)
            if (
                path.is_absolute()
                or str(path) != raw
                or len(raw) > 240
                or any(not part or part in {".", "..", ".git"} for part in raw.split("/"))
                or any(char.isspace() or char in "*?[]\\\\" for char in raw)
            ):
                raise ValueError("Expected exact repository-relative file paths.")
        if len(set(paths)) != len(paths):
            raise ValueError("Duplicate paths.")
        return paths


class WorkerAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation: Literal["start", "renew", "release", "result"]
    fencing_token: StrictInt = Field(gt=0)
    result: str | None = Field(default=None, max_length=4096)
    failed: bool = Field(default=False, strict=True)


def _operator(subject: WorkloadSubject) -> bool:
    return subject.kind == "service" and str(subject.identity_id) == os.environ.get(
        "GMV_ASSIGNMENT_PILOT_OPERATOR"
    )


@contextmanager
def _transaction() -> Iterator[tuple[Session, datetime]]:
    url = database_url()
    if url is None:
        raise HTTPException(503)
    with open_session(url) as session, session.begin():
        session.execute(text("SET TRANSACTION ISOLATION LEVEL READ COMMITTED"))
        session.execute(text("SET LOCAL lock_timeout = '5s'"))
        session.execute(text("SELECT id FROM assignment_pilot_lock WHERE id = 1 FOR UPDATE")).one()
        now = session.execute(text("SELECT clock_timestamp()")).scalar_one()
        yield session, now


def _event(
    session: Session, item_id: UUID, actor: UUID | None, op: str, now: datetime, details: dict
) -> None:
    session.execute(
        text(
            "INSERT INTO assignment_pilot_events"
            " (item_id, actor_id, operation, occurred_at, details)"
            " VALUES (:item, :actor, :op, :now, CAST(:details AS jsonb))"
        ),
        {"item": item_id, "actor": actor, "op": op, "now": now, "details": json.dumps(details)},
    )


def _state(item_id: UUID, data: dict) -> WorkItemState:
    assignment = data.get("assignment")
    if assignment is not None:
        assignment = Assignment(
            str(item_id),
            assignment["worker_id"],
            datetime.fromisoformat(assignment["expires_at"]),
            assignment["fencing_token"],
            AssignmentStatus(assignment["status"]),
        )
    return WorkItemState(WorkItemStatus(data["status"]), assignment, data.get("result"))


def _serialize(state: WorkItemState) -> dict:
    assignment = state.assignment
    payload = None
    if assignment is not None:
        payload = assignment._asdict()
        payload["expires_at"] = assignment.expires_at.isoformat()
    return {"status": state.status, "assignment": payload, "result": state.result}


def _row(session: Session, item_id: UUID):
    row = session.execute(
        text("SELECT mandate, state FROM assignment_pilot_items WHERE id = :id"), {"id": item_id}
    ).one_or_none()
    if row is None:
        raise HTTPException(404)
    return row


def _worker(subject: WorkloadSubject, mandate: Mandate) -> None:
    if subject.kind != "worker" or subject.identity_id != mandate.worker_id:
        raise HTTPException(403)


def _wip(session: Session, now: datetime) -> int:
    return session.execute(
        text(
            "SELECT count(*) FROM assignment_pilot_items"
            " WHERE state->'assignment'->>'status' = 'active'"
            " AND (state->'assignment'->>'expires_at')::timestamptz > :now"
        ),
        {"now": now},
    ).scalar_one()


def _readback(session: Session, now: datetime, mandate: Mandate, state: dict) -> dict:
    assignment = state["assignment"]
    lease_valid = (
        assignment is not None
        and assignment["status"] == AssignmentStatus.ACTIVE
        and datetime.fromisoformat(assignment["expires_at"]) > now
        and mandate.expires_at > now
    )
    return {
        "mandate": mandate,
        "work_item": state,
        "lease_valid": lease_valid,
        "wip": _wip(session, now),
        "wip_limit": WIP_LIMIT,
    }


@router.put("/work-items/{item_id}")
def register(item_id: UUID, mandate: Mandate, subject: Subject) -> dict:
    if not _operator(subject) or mandate.worker_id == subject.identity_id:
        raise HTTPException(403)
    with _transaction() as (session, now):
        if mandate.expires_at <= now:
            raise HTTPException(400)
        state = _serialize(WorkItemState(WorkItemStatus.READY))
        inserted = session.execute(
            text(
                "INSERT INTO assignment_pilot_items (id, mandate, state)"
                " VALUES (:id, CAST(:mandate AS jsonb), CAST(:state AS jsonb))"
                " ON CONFLICT (id) DO NOTHING RETURNING id"
            ),
            {
                "id": item_id,
                "mandate": mandate.model_dump_json(),
                "state": json.dumps(state),
            },
        ).scalar_one_or_none()
        if inserted is None:
            row = _row(session, item_id)
            if Mandate.model_validate(row.mandate) != mandate:
                raise HTTPException(409)
            state = row.state
        else:
            _event(session, item_id, subject.identity_id, "register", now, {})
        return _readback(session, now, mandate, state)


@router.get("/work-items/{item_id}")
def readback(item_id: UUID, subject: Subject) -> dict:
    with _transaction() as (session, now):
        row = _row(session, item_id)
        mandate = Mandate.model_validate(row.mandate)
        if not _operator(subject):
            _worker(subject, mandate)
        return _readback(session, now, mandate, row.state)


@router.post("/work-items/{item_id}/claim")
def claim(item_id: UUID, subject: Subject) -> dict:
    return _operate(item_id, subject, None)


@router.post("/work-items/{item_id}/actions")
def act(item_id: UUID, action: WorkerAction, subject: Subject) -> dict:
    if action.operation == "result":
        if action.result is None:
            raise HTTPException(400)
    elif action.result is not None or action.failed:
        raise HTTPException(400)
    return _operate(item_id, subject, action)


def _operate(item_id: UUID, subject: WorkloadSubject, action: WorkerAction | None) -> dict:
    with _transaction() as (session, now):
        row = _row(session, item_id)
        mandate = Mandate.model_validate(row.mandate)
        _worker(subject, mandate)
        remaining = mandate.expires_at - now
        if remaining <= timedelta(0):
            raise HTTPException(403)
        key = str(item_id)
        worker = WorkerPrincipal(str(subject.identity_id))
        authority = AssignmentAuthority.from_persisted_state(
            {key: _state(item_id, row.state)},
            [worker],
            lease_duration=min(LEASE_DURATION, remaining),
            clock=lambda: now,
            wip_limit=WIP_LIMIT,
        )
        if action is None:
            if _wip(session, now) >= WIP_LIMIT:
                raise HTTPException(409)
            authority.expire_leases()
            authority.claim(key, worker)
        elif action.operation == "result":
            authority.submit_result(
                key, worker, action.fencing_token, action.result, failed=action.failed
            )
        else:
            operation = {
                "start": authority.start,
                "renew": authority.renew,
                "release": authority.release,
            }[action.operation]
            operation(key, worker, action.fencing_token)
        snapshot = authority.snapshot()
        state = snapshot.work_items[key]
        lease_ceiling = min(mandate.expires_at, now + LEASE_DURATION)
        if state.assignment.expires_at > lease_ceiling:
            state = state._replace(assignment=state.assignment._replace(expires_at=lease_ceiling))
        encoded = _serialize(state)
        session.execute(
            text("UPDATE assignment_pilot_items SET state = CAST(:state AS jsonb) WHERE id = :id"),
            {"id": item_id, "state": json.dumps(encoded)},
        )
        for event in snapshot.audit_events:
            _event(
                session,
                item_id,
                UUID(event.worker_id) if event.worker_id is not None else None,
                event.operation,
                event.occurred_at,
                {
                    "from_status": event.from_status,
                    "to_status": event.to_status,
                    "fencing_token": event.fencing_token,
                },
            )
        return _readback(session, now, mandate, encoded)
