"""Portal HTTP routes under ``/v1/portal`` for fictional T3 data.

Writes are idempotent per workload, operation and ``Idempotency-Key``. The stored
response lives in ``portal_idempotency_keys`` and is written in the same
transaction as the resource. A replay returns the same answer after authorization.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Request
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    MetaData,
    Row,
    Select,
    String,
    Table,
    Uuid,
    bindparam,
    false,
    insert,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.sql.selectable import Join

from app.config import database_url
from app.credentials import WorkloadSubject
from app.db import (
    open_session,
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
from app.domain.errors import DomainContractError, ErrorCode
from app.scopes import require_scope

router = APIRouter(prefix="/v1/portal")

_IDEMPOTENCY_MAX = 128
_CONTACT_FIELDS = frozenset({"name", "email", "telefon", "adresse"})

portal_directory_bindings = Table(
    "portal_directory_bindings",
    MetaData(),
    Column("identity_id", Uuid, primary_key=True),
    Column("role", String, nullable=False),
    Column("entry_id", Uuid, nullable=False),
    CheckConstraint("role IN ('seller', 'creator')", name="portal_directory_bindings_role_check"),
)


@dataclass(frozen=True)
class PortalDirectoryBinding:
    """Server-side association between a workload and a portal directory entry."""

    role: Literal["seller", "creator"]
    entry_id: uuid.UUID


def _read_binding(
    request: Request,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.read"))],
) -> PortalDirectoryBinding | None:
    _reject_contact_query(request)
    try:
        with open_session(_database()) as session:
            return _lookup_binding(session, subject.identity_id)
    except SQLAlchemyError as exc:
        raise _internal() from exc


def _lookup_binding(session: Session, identity_id: uuid.UUID) -> PortalDirectoryBinding | None:
    bindings = portal_directory_bindings.c
    row = session.execute(
        select(bindings.role, bindings.entry_id).where(bindings.identity_id == identity_id)
    ).one_or_none()
    if row is None or row.role not in ("seller", "creator"):
        return None
    return PortalDirectoryBinding(row.role, row.entry_id)


def _write_binding(
    session: Session, subject: WorkloadSubject, role: Literal["seller", "creator"]
) -> PortalDirectoryBinding:
    binding = _lookup_binding(session, subject.identity_id)
    if binding is None or binding.role != role:
        raise _v1_error(ErrorCode.FORBIDDEN, "Zugriff verweigert.")
    return binding


PortalReader = Annotated[PortalDirectoryBinding | None, Depends(_read_binding)]


def _v1_error(code: ErrorCode, message: str) -> DomainContractError:
    return DomainContractError(code, message)


def _internal() -> DomainContractError:
    return _v1_error(ErrorCode.INTERNAL, "Interner Fehler.")


def _not_found() -> DomainContractError:
    return _v1_error(ErrorCode.NOT_FOUND, "Nicht gefunden.")


def _database():
    url = database_url()
    if url is None:
        raise _internal()
    return url


def _reject_contact_query(request: Request) -> None:
    if _CONTACT_FIELDS.intersection(request.query_params):
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")


def require_idempotency_key(
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> str:
    _reject_contact_query(request)
    if idempotency_key is None or not idempotency_key.strip():
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")
    key = idempotency_key.strip()
    if len(key) > _IDEMPOTENCY_MAX:
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")
    return key


def _request_hash(operation: str, payload: BaseModel) -> str:
    body = json.dumps(
        {"operation": operation, "body": payload.model_dump(mode="json")},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _idempotent_create(
    *,
    subject: WorkloadSubject,
    operation: str,
    key: str,
    payload: BaseModel,
    role: Literal["seller", "creator"],
    reference_id: uuid.UUID,
    resource_reference: Column,
    owned_references: Select,
    build: Callable[[Session], dict[str, str]],
    validate_reference: Callable[[Row], None] | None = None,
) -> dict[str, str]:
    """Authorize the reference and any stored result before handling the key.

    An advisory transaction lock serializes concurrent requests with the same key.
    Failures are not stored, so the caller may retry after fixing the cause.
    """
    digest = _request_hash(operation, payload)
    lock_name = f"{subject.identity_id}|{operation}|{key}"
    try:
        with open_session(_database()) as session:
            session.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:name, 0))"),
                {"name": lock_name},
            )
            binding = _write_binding(session, subject, role)
            owned = owned_references.subquery()
            parameters = {"entry_id": binding.entry_id}
            reference = session.execute(
                select(owned).where(owned.c.id == reference_id), parameters
            ).one_or_none()
            if reference is None:
                raise _not_found()
            if validate_reference is not None:
                validate_reference(reference)

            stored = session.execute(
                select(
                    portal_idempotency_keys.c.request_hash,
                    portal_idempotency_keys.c.response_body,
                ).where(
                    portal_idempotency_keys.c.workload == subject.identity_id,
                    portal_idempotency_keys.c.operation == operation,
                    portal_idempotency_keys.c.key == key,
                )
            ).one_or_none()
            if stored is not None:
                # Older keys may point to resources outside the current binding.
                try:
                    resource_id = uuid.UUID(stored.response_body["id"])
                except (AttributeError, KeyError, TypeError, ValueError):
                    raise _not_found() from None
                resource = resource_reference.table
                owned_result = session.execute(
                    select(resource.c.id)
                    .join(owned, resource_reference == owned.c.id)
                    .where(resource.c.id == resource_id),
                    parameters,
                ).scalar_one_or_none()
                if owned_result is None:
                    raise _not_found()
                if stored.request_hash != digest:
                    raise _v1_error(ErrorCode.IDEMPOTENCY_CONFLICT, "Zustandskonflikt.")
                return dict(stored.response_body)
            body = build(session)
            session.execute(
                insert(portal_idempotency_keys).values(
                    id=uuid.uuid4(),
                    workload=subject.identity_id,
                    operation=operation,
                    key=key,
                    request_hash=digest,
                    response_status=201,
                    response_body=body,
                )
            )
            session.commit()
            return body
    except DomainContractError:
        raise
    except IntegrityError as exc:
        raise _v1_error(ErrorCode.INVALID_STATE, "Zustandskonflikt.") from exc
    except SQLAlchemyError as exc:
        raise _internal() from exc


def _visibility_filter(table, binding: PortalDirectoryBinding):
    if table is portal_sellers:
        return table.c.id == binding.entry_id if binding.role == "seller" else false()
    if table is portal_creators:
        return table.c.id == binding.entry_id if binding.role == "creator" else false()
    if binding.role == "creator":
        creator_id = table.c.get("creator_id")
        return creator_id == binding.entry_id if creator_id is not None else false()
    if table is portal_products:
        return table.c.seller_id == binding.entry_id
    seller_products = select(portal_products.c.id).where(
        portal_products.c.seller_id == binding.entry_id
    )
    return table.c.product_id.in_(seller_products)


def _list_page(
    table,
    cursor: str | None,
    limit: int,
    columns: tuple[str, ...],
    binding: PortalDirectoryBinding | None,
) -> dict[str, Any]:
    after = None
    if cursor is not None:
        try:
            after = uuid.UUID(cursor)
        except ValueError as exc:
            raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.") from exc
    if binding is None:
        return {"items": [], "next_cursor": None}
    try:
        with open_session(_database()) as session:
            stmt = select(table).where(_visibility_filter(table, binding)).order_by(table.c.id)
            if after is not None:
                stmt = stmt.where(table.c.id > after)
            stmt = stmt.limit(limit + 1)
            rows = [dict(row) for row in session.execute(stmt).mappings().all()]
    except SQLAlchemyError as exc:
        raise _internal() from exc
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
        if table in (portal_sellers, portal_creators):
            item.update(region="Fiktive Testregion", data_source="Fiktives Pilotbeispiel")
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
    quantity: int = Field(..., ge=1, le=2147483647)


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
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(
        portal_creators,
        cursor,
        limit,
        ("id", "role", "label", "region", "data_source", "legal_basis", "status"),
        binding,
    )


@router.get("/sellers")
def list_sellers(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(
        portal_sellers,
        cursor,
        limit,
        ("id", "role", "label", "region", "data_source", "legal_basis", "status"),
        binding,
    )


@router.get("/products")
def list_products(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(portal_products, cursor, limit, ("id", "seller_id", "label"), binding)


def _check_limit(limit: int) -> None:
    if limit < 1 or limit > 100:
        raise _v1_error(ErrorCode.VALIDATION_ERROR, "Ungültige Eingabe.")


@router.get("/campaigns")
def list_campaigns(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    return _list_page(
        portal_campaigns,
        cursor,
        limit,
        ("id", "product_id", "video_format", "sample_available"),
        binding,
    )


@router.post("/campaigns", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def build(session: Session) -> dict[str, str]:
        created = uuid.uuid4()
        session.execute(
            insert(portal_campaigns).values(
                id=created,
                product_id=payload.product_id,
                video_format=payload.video_format,
                sample_available=payload.sample_available,
            )
        )
        return {"id": str(created)}

    return _idempotent_create(
        subject=subject,
        operation="POST /v1/portal/campaigns",
        key=idempotency_key,
        payload=payload,
        role="seller",
        reference_id=payload.product_id,
        resource_reference=portal_campaigns.c.product_id,
        owned_references=select(portal_products.c.id).where(
            portal_products.c.seller_id == bindparam("entry_id")
        ),
        build=build,
    )


@router.get("/interests")
def list_interests(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    interests = (
        select(
            portal_interests.c.id,
            portal_interests.c.campaign_id,
            portal_interests.c.creator_id,
            portal_campaigns.c.product_id,
        )
        .select_from(portal_interests)
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .subquery()
    )
    return _list_page(
        interests, cursor, limit, ("id", "campaign_id", "creator_id", "product_id"), binding
    )


@router.post("/interests", status_code=201)
def create_interest(
    payload: InterestCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    # Fail closed until the creator-to-campaign association exists (GH-219).
    raise _not_found()


@router.get("/sample-requests")
def list_sample_requests(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    requests = (
        select(
            portal_sample_requests.c.id,
            portal_sample_requests.c.interest_id,
            portal_sample_requests.c.quantity,
            portal_interests.c.campaign_id,
            portal_interests.c.creator_id,
            portal_campaigns.c.product_id,
            portal_decisions.c.id.label("decision_id"),
        )
        .select_from(portal_sample_requests)
        .join(portal_interests, portal_sample_requests.c.interest_id == portal_interests.c.id)
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .outerjoin(
            portal_decisions, portal_decisions.c.sample_request_id == portal_sample_requests.c.id
        )
        .subquery()
    )
    return _list_page(
        requests,
        cursor,
        limit,
        ("id", "interest_id", "quantity", "campaign_id", "product_id", "decision_id"),
        binding,
    )


@router.post("/sample-requests", status_code=201)
def create_sample_request(
    payload: SampleRequestCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def build(session: Session) -> dict[str, str]:
        created = uuid.uuid4()
        session.execute(
            insert(portal_sample_requests).values(
                id=created, interest_id=payload.interest_id, quantity=payload.quantity
            )
        )
        return {"id": str(created)}

    return _idempotent_create(
        subject=subject,
        operation="POST /v1/portal/sample-requests",
        key=idempotency_key,
        payload=payload,
        role="creator",
        reference_id=payload.interest_id,
        resource_reference=portal_sample_requests.c.interest_id,
        owned_references=select(portal_interests.c.id).where(
            portal_interests.c.creator_id == bindparam("entry_id")
        ),
        build=build,
    )


@router.get("/decisions")
def list_decisions(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    decisions = (
        select(
            portal_decisions.c.id,
            portal_decisions.c.sample_request_id,
            portal_decisions.c.outcome,
            portal_decisions.c.reason,
            portal_sample_requests.c.interest_id,
            portal_interests.c.campaign_id,
            portal_interests.c.creator_id,
            portal_campaigns.c.product_id,
        )
        .select_from(portal_decisions)
        .join(
            portal_sample_requests,
            portal_decisions.c.sample_request_id == portal_sample_requests.c.id,
        )
        .join(portal_interests, portal_sample_requests.c.interest_id == portal_interests.c.id)
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .subquery()
    )
    return _list_page(
        decisions,
        cursor,
        limit,
        (
            "id",
            "sample_request_id",
            "outcome",
            "reason",
            "interest_id",
            "campaign_id",
            "product_id",
        ),
        binding,
    )


def _sample_request_context() -> Join:
    return portal_sample_requests.join(
        portal_interests, portal_sample_requests.c.interest_id == portal_interests.c.id
    )


def _decision_context() -> Join:
    return _sample_request_context().join(
        portal_decisions, portal_decisions.c.sample_request_id == portal_sample_requests.c.id
    )


def _seller_references(reference: Column, context: Join) -> Select:
    return (
        select(reference)
        .select_from(context)
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .join(portal_products, portal_campaigns.c.product_id == portal_products.c.id)
        .where(portal_products.c.seller_id == bindparam("entry_id"))
    )


@router.post("/decisions", status_code=201)
def create_decision(
    payload: DecisionCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def build(session: Session) -> dict[str, str]:
        created = uuid.uuid4()
        session.execute(
            insert(portal_decisions).values(
                id=created,
                sample_request_id=payload.sample_request_id,
                outcome=payload.outcome,
                reason=payload.reason,
            )
        )
        return {"id": str(created)}

    return _idempotent_create(
        subject=subject,
        operation="POST /v1/portal/decisions",
        key=idempotency_key,
        payload=payload,
        role="seller",
        reference_id=payload.sample_request_id,
        resource_reference=portal_decisions.c.sample_request_id,
        owned_references=_seller_references(portal_sample_requests.c.id, _sample_request_context()),
        build=build,
    )


def _video_link_context() -> Join:
    return _decision_context().join(
        portal_video_links, portal_video_links.c.decision_id == portal_decisions.c.id
    )


@router.get("/video-links")
def list_video_links(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    links = (
        select(
            portal_video_links.c.id,
            portal_video_links.c.decision_id,
            portal_video_links.c.video_url,
            portal_decisions.c.sample_request_id,
            portal_interests.c.campaign_id,
            portal_interests.c.creator_id,
            portal_campaigns.c.product_id,
        )
        .select_from(_video_link_context())
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .subquery()
    )
    return _list_page(
        links,
        cursor,
        limit,
        ("id", "decision_id", "video_url", "sample_request_id", "campaign_id", "product_id"),
        binding,
    )


@router.post("/video-links", status_code=201)
def create_video_link(
    payload: VideoLinkCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def validate_reference(reference: Row) -> None:
        if reference.outcome != "approved":
            raise _v1_error(ErrorCode.INVALID_STATE, "Zustandskonflikt.")

    def build(session: Session) -> dict[str, str]:
        created = uuid.uuid4()
        session.execute(
            insert(portal_video_links).values(
                id=created,
                decision_id=payload.decision_id,
                decision_outcome="approved",
                video_url=str(payload.video_url),
            )
        )
        return {"id": str(created)}

    return _idempotent_create(
        subject=subject,
        operation="POST /v1/portal/video-links",
        key=idempotency_key,
        payload=payload,
        role="creator",
        reference_id=payload.decision_id,
        resource_reference=portal_video_links.c.decision_id,
        owned_references=(
            select(portal_decisions.c.id, portal_decisions.c.outcome)
            .select_from(_decision_context())
            .where(portal_interests.c.creator_id == bindparam("entry_id"))
        ),
        build=build,
        validate_reference=validate_reference,
    )


@router.get("/feedback-items")
def list_feedback_items(
    binding: PortalReader,
    cursor: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    _check_limit(limit)
    feedback = (
        select(
            portal_feedback_items.c.id,
            portal_feedback_items.c.video_link_id,
            portal_feedback_items.c.note,
            portal_video_links.c.decision_id,
            portal_interests.c.campaign_id,
            portal_interests.c.creator_id,
            portal_campaigns.c.product_id,
        )
        .select_from(
            _video_link_context().join(
                portal_feedback_items,
                portal_feedback_items.c.video_link_id == portal_video_links.c.id,
            )
        )
        .join(portal_campaigns, portal_interests.c.campaign_id == portal_campaigns.c.id)
        .subquery()
    )
    return _list_page(
        feedback,
        cursor,
        limit,
        ("id", "video_link_id", "note", "decision_id", "campaign_id", "product_id"),
        binding,
    )


@router.post("/feedback-items", status_code=201)
def create_feedback(
    payload: FeedbackCreate,
    subject: Annotated[WorkloadSubject, Depends(require_scope("portal.write"))],
    idempotency_key: Annotated[str, Depends(require_idempotency_key)],
) -> dict[str, str]:
    def build(session: Session) -> dict[str, str]:
        created = uuid.uuid4()
        session.execute(
            insert(portal_feedback_items).values(
                id=created, video_link_id=payload.video_link_id, note=payload.note
            )
        )
        return {"id": str(created)}

    return _idempotent_create(
        subject=subject,
        operation="POST /v1/portal/feedback-items",
        key=idempotency_key,
        payload=payload,
        role="seller",
        reference_id=payload.video_link_id,
        resource_reference=portal_feedback_items.c.video_link_id,
        owned_references=_seller_references(portal_video_links.c.id, _video_link_context()),
        build=build,
    )
