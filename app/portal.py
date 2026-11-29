"""Portal HTTP routes under ``/v1/portal`` for fictional T3 data."""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import database_url
from app.credentials import WorkloadSubject
from app.db import (
    open_session,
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
from app.domain.errors import DomainContractError, ErrorCode
from app.scopes import require_scope

router = APIRouter(prefix="/v1/portal")

_IDEMPOTENCY_MAX = 128
_idem_lock = threading.Lock()
_idempotency: dict[tuple[str, str, str], tuple[str, dict[str, str]]] = {}


def reset_idempotency() -> None:
    with _idem_lock:
        _idempotency.clear()


def _v1_error(code: ErrorCode, message: str) -> DomainContractError:
    return DomainContractError(code, message)


def _database():
    url = database_url()
    if url is None:
        raise _v1_error(ErrorCode.INTERNAL, "Interner Fehler.")
    return url


def require_idempotency_key(
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> str:
    if idempotency_key is None or not idempotency_key.strip():
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")
    key = idempotency_key.strip()
    if len(key) > _IDEMPOTENCY_MAX:
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")
    return key


def _fingerprint(payload: BaseModel) -> str:
    body = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _recall_or_store(
    *,
    subject: WorkloadSubject,
    route: str,
    key: str,
    payload: BaseModel,
    factory,
) -> dict[str, str]:
    digest = _fingerprint(payload)
    slot = (str(subject.identity_id), route, key)
    with _idem_lock:
        existing = _idempotency.get(slot)
        if existing is not None:
            stored_digest, body = existing
            if stored_digest != digest:
                raise _v1_error(ErrorCode.IDEMPOTENCY_CONFLICT, "Zustandskonflikt.")
            return body
        body = factory()
        _idempotency[slot] = (digest, body)
        return body


def _row(table, **filters) -> dict[str, Any] | None:
    url = _database()
    try:
        with open_session(url) as session:
            stmt = select(table)
            for column, value in filters.items():
                stmt = stmt.where(getattr(table.c, column) == value)
            found = session.execute(stmt).mappings().one_or_none()
    except SQLAlchemyError as exc:
        raise _v1_error(ErrorCode.INTERNAL, "Interner Fehler.") from exc
    return dict(found) if found is not None else None


def _insert(table, values: dict[str, Any]) -> None:
    url = _database()
    try:
        with open_session(url) as session:
            session.execute(insert(table).values(**values))
            session.commit()
    except IntegrityError as exc:
        raise _v1_error(ErrorCode.INVALID_STATE, "Zustandskonflikt.") from exc
    except SQLAlchemyError as exc:
        raise _v1_error(ErrorCode.INTERNAL, "Interner Fehler.") from exc


def _list_page(table, cursor: str | None, limit: int, columns: tuple[str, ...]) -> dict[str, Any]:
    after = None
    if cursor is not None:
        try:
            after = uuid.UUID(cursor)
        except ValueError as exc:
            raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.") from exc
    url = _database()
    try:
        with open_session(url) as session:
            stmt = select(table).order_by(table.c.id)
            if after is not None:
                stmt = stmt.where(table.c.id > after)
            stmt = stmt.limit(limit + 1)
            rows = [dict(row) for row in session.execute(stmt).mappings().all()]
    except SQLAlchemyError as exc:
        raise _v1_error(ErrorCode.INTERNAL, "Interner Fehler.") from exc
    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        next_cursor = str(rows[-1]["id"])
    items = []
    for row in rows:
        item = {}
        for name in columns:
            value = row[name]
            item[name] = str(value) if isinstance(value, uuid.UUID) else value
        items.append(item)
    return {"items": items, "next_cursor": next_cursor}


class CampaignCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: uuid.UUID
    video_format: str
    sample_available: bool

    @field_validator("video_format")
    @classmethod
    def _format(cls, value: str) -> str:
        if value not in {"portrait", "landscape", "square"}:
            raise ValueError("ungültiges Videoformat")
        return value


class InterestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    campaign_id: uuid.UUID
    creator_id: uuid.UUID


class SampleRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    interest_id: uuid.UUID
    quantity: int = Field(..., ge=1)


class DecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sample_request_id: uuid.UUID
    outcome: str
    reason: str = Field(..., min_length=1)

    @field_validator("outcome")
    @classmethod
    def _outcome(cls, value: str) -> str:
        if value not in {"approved", "rejected"}:
            raise ValueError("ungültige Entscheidung")
        return value


class VideoLinkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision_id: uuid.UUID
    video_url: AnyHttpUrl

    @field_validator("video_url")
    @classmethod
    def _url(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        if not str(value).startswith("https://example.invalid/"):
            raise ValueError("ungültige Video-URL")
        return value


class FeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    video_link_id: uuid.UUID
    note: str = Field(..., min_length=1)


@router.get("/creators")
def list_creators(
    _subject: Annotated[WorkloadSubject, Depends(require_scope("portal.read"))],
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(
        portal_creators,
        cursor,
        limit,
        ("id", "role", "label", "region", "data_source", "legal_basis", "status"),
    )


@router.get("/sellers")
def list_sellers(
    _subject: Annotated[WorkloadSubject, Depends(require_scope("portal.read"))],
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(
        portal_sellers,
        cursor,
        limit,
        ("id", "role", "label", "region", "data_source", "legal_basis", "status"),
    )


@router.get("/products")
def list_products(
    _subject: Annotated[WorkloadSubject, Depends(require_scope("portal.read"))],
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(portal_products, cursor, limit, ("id", "seller_id", "label"))


def _check_limit(limit: int) -> None:
    if limit < 1 or limit > 100:
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")


@router.post("/campaigns", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        if _row(portal_products, id=payload.product_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        created = uuid.uuid4()
        _insert(
            portal_campaigns,
            {
                "id": created,
                "product_id": payload.product_id,
                "video_format": payload.video_format,
                "sample_available": payload.sample_available,
            },
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject, route="campaigns", key=idempotency_key, payload=payload, factory=factory
    )


@router.post("/interests", status_code=201)
def create_interest(
    payload: InterestCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        if _row(portal_campaigns, id=payload.campaign_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        if _row(portal_creators, id=payload.creator_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        created = uuid.uuid4()
        _insert(
            portal_interests,
            {
                "id": created,
                "campaign_id": payload.campaign_id,
                "creator_id": payload.creator_id,
            },
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject, route="interests", key=idempotency_key, payload=payload, factory=factory
    )


@router.post("/sample-requests", status_code=201)
def create_sample_request(
    payload: SampleRequestCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        if _row(portal_interests, id=payload.interest_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        created = uuid.uuid4()
        _insert(
            portal_sample_requests,
            {
                "id": created,
                "interest_id": payload.interest_id,
                "quantity": payload.quantity,
            },
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject,
        route="sample-requests",
        key=idempotency_key,
        payload=payload,
        factory=factory,
    )


@router.post("/decisions", status_code=201)
def create_decision(
    payload: DecisionCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        if _row(portal_sample_requests, id=payload.sample_request_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        created = uuid.uuid4()
        _insert(
            portal_decisions,
            {
                "id": created,
                "sample_request_id": payload.sample_request_id,
                "outcome": payload.outcome,
                "reason": payload.reason,
            },
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject, route="decisions", key=idempotency_key, payload=payload, factory=factory
    )


@router.post("/video-links", status_code=201)
def create_video_link(
    payload: VideoLinkCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        decision = _row(portal_decisions, id=payload.decision_id)
        if decision is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        if decision["outcome"] != "approved":
            raise _v1_error(ErrorCode.INVALID_STATE, "Zustandskonflikt.")
        created = uuid.uuid4()
        _insert(
            portal_video_links,
            {
                "id": created,
                "decision_id": payload.decision_id,
                "decision_outcome": "approved",
                "video_url": str(payload.video_url),
            },
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject, route="video-links", key=idempotency_key, payload=payload, factory=factory
    )


@router.post("/feedback-items", status_code=201)
def create_feedback(
    payload: FeedbackCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def factory() -> dict[str, str]:
        if _row(portal_video_links, id=payload.video_link_id) is None:
            raise _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")
        created = uuid.uuid4()
        _insert(
            portal_feedback_items,
            {"id": created, "video_link_id": payload.video_link_id, "note": payload.note},
        )
        return {"id": str(created)}

    return _recall_or_store(
        subject=subject,
        route="feedback-items",
        key=idempotency_key,
        payload=payload,
        factory=factory,
    )
