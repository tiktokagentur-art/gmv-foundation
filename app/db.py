"""Database connectivity, the schema marker and Portal table definitions."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from pydantic import SecretStr
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    create_engine,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)

_CONNECT_TIMEOUT_SECONDS = 3


class Base(DeclarativeBase):
    pass


class SchemaMeta(Base):
    """One row per applied foundation schema version."""

    __tablename__ = "schema_meta"

    version: Mapped[str] = mapped_column(String(64), primary_key=True)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


def _portal_table(resource: str, *items) -> Table:
    return Table(f"portal_{resource}", Base.metadata, Column("id", Uuid, primary_key=True), *items)


def _portal_directory(resource: str, role: str) -> Table:
    return _portal_table(
        resource,
        Column("role", String, nullable=False),
        Column("label", Text, nullable=False),
        Column("region", Text, nullable=False),
        Column("data_source", Text, nullable=False),
        Column("legal_basis", String, nullable=False),
        Column("status", String, nullable=False),
        CheckConstraint(f"role = '{role}'", name=f"portal_{resource}_role_check"),
        CheckConstraint(
            "label <> '' AND region <> '' AND data_source <> ''",
            name=f"portal_{resource}_directory_text_check",
        ),
        CheckConstraint(
            "legal_basis = 'platzhalter-bis-datenschutzpruefung' AND status = 'fiktiv'",
            name=f"portal_{resource}_pilot_check",
        ),
    )


portal_creators = _portal_directory("creators", "creator")
portal_sellers = _portal_directory("sellers", "seller")
portal_products = _portal_table(
    "products",
    Column("seller_id", Uuid, ForeignKey("portal_sellers.id"), nullable=False),
    Column("label", Text, nullable=False),
    CheckConstraint("label <> ''", name="portal_products_label_check"),
)
portal_campaigns = _portal_table(
    "campaigns",
    Column("product_id", Uuid, ForeignKey("portal_products.id"), nullable=False),
    Column("video_format", String, nullable=False),
    Column("sample_available", Boolean, nullable=False),
    CheckConstraint(
        "video_format IN ('portrait', 'landscape', 'square')", name="portal_campaigns_format_check"
    ),
)
portal_interests = _portal_table(
    "interests",
    Column("campaign_id", Uuid, ForeignKey("portal_campaigns.id"), nullable=False),
    Column("creator_id", Uuid, ForeignKey("portal_creators.id"), nullable=False),
)
portal_sample_requests = _portal_table(
    "sample_requests",
    Column("interest_id", Uuid, ForeignKey("portal_interests.id"), nullable=False),
    Column("quantity", Integer, nullable=False),
    CheckConstraint("quantity >= 1", name="portal_sample_requests_quantity_check"),
)
portal_decisions = _portal_table(
    "decisions",
    Column("sample_request_id", Uuid, ForeignKey("portal_sample_requests.id"), nullable=False),
    Column("outcome", String, nullable=False),
    Column("reason", Text, nullable=False),
    UniqueConstraint(
        "sample_request_id",
        name="portal_decisions_sample_request_id_key",
    ),
    UniqueConstraint("id", "outcome", name="portal_decisions_id_outcome_key"),
    CheckConstraint("outcome IN ('approved', 'rejected')", name="portal_decisions_outcome_check"),
    CheckConstraint("reason <> ''", name="portal_decisions_reason_check"),
)
portal_video_links = _portal_table(
    "video_links",
    Column("decision_id", Uuid, nullable=False),
    Column("decision_outcome", String, nullable=False, server_default="approved"),
    Column("video_url", Text, nullable=False),
    ForeignKeyConstraint(
        ["decision_id", "decision_outcome"],
        ["portal_decisions.id", "portal_decisions.outcome"],
        name="portal_video_links_decision_fk",
    ),
    CheckConstraint("decision_outcome = 'approved'", name="portal_video_links_outcome_check"),
    CheckConstraint(
        "video_url LIKE 'https://example.invalid/%'",
        name="portal_video_links_url_check",
    ),
)
portal_feedback_items = _portal_table(
    "feedback_items",
    Column("video_link_id", Uuid, ForeignKey("portal_video_links.id"), nullable=False),
    Column("note", Text, nullable=False),
    CheckConstraint("note <> ''", name="portal_feedback_items_note_check"),
)
portal_idempotency_keys = Table(
    "portal_idempotency_keys",
    Base.metadata,
    Column("id", Uuid, primary_key=True),
    Column("workload", Uuid, nullable=False),
    Column("operation", String(128), nullable=False),
    Column("key", String(128), nullable=False),
    Column("request_hash", String(64), nullable=False),
    Column("response_status", Integer, nullable=False),
    Column("response_body", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    UniqueConstraint(
        "workload",
        "operation",
        "key",
        name="portal_idempotency_keys_workload_operation_key_key",
    ),
    CheckConstraint("request_hash ~ '^[0-9a-f]{64}$'", name="portal_idempotency_keys_hash_check"),
    CheckConstraint(
        "response_status BETWEEN 200 AND 299", name="portal_idempotency_keys_status_check"
    ),
    CheckConstraint("key <> ''", name="portal_idempotency_keys_key_check"),
)
portal_workload_scopes = Table(
    "portal_workload_scopes",
    Base.metadata,
    Column("identity_id", Uuid, primary_key=True),
    Column("scope", String(32), primary_key=True),
    Column("granted_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint(
        "scope IN ('portal.read', 'portal.write', 'portal.admin')",
        name="portal_workload_scopes_scope_check",
    ),
)


@contextmanager
def open_session(url: SecretStr) -> Iterator[Session]:
    """Open a short-lived session. The URL is read only while connecting.

    Statement parameters are hidden, so a credential hash does not land in an
    engine error string.
    """
    engine = create_engine(
        url.get_secret_value(),
        poolclass=NullPool,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": _CONNECT_TIMEOUT_SECONDS},
    )
    try:
        with Session(engine) as session:
            yield session
    finally:
        engine.dispose()


def database_ready(url: SecretStr) -> bool:
    try:
        engine = create_engine(
            url.get_secret_value(),
            poolclass=NullPool,
            pool_pre_ping=True,
            connect_args={"connect_timeout": _CONNECT_TIMEOUT_SECONDS},
        )
    except Exception as exc:
        _log_failure(exc)
        return False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        _log_failure(exc)
        return False
    finally:
        engine.dispose()


def _log_failure(exc: Exception) -> None:
    logger.warning(
        "database readiness check failed",
        extra={"error_type": type(exc).__name__},
    )
