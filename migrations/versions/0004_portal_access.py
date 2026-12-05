"""Add Portal idempotency keys and workload scope grants.

Revision ID: 0004
Revises: 0003

Additive only. ``portal_idempotency_keys`` keeps the stored response of a
Portal write per workload, operation and ``Idempotency-Key`` (see
docs/API_SPECIFICATION.md). ``portal_workload_scopes`` holds the Portal scopes of
a workload identity (``credentials.identity_id``, ADR-0008). An identity without a
row has no scope and is denied. No grant is created here: this migration and the
seeds never grant a scope to any real key.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "portal_idempotency_keys",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("workload", sa.Uuid(), nullable=False),
        sa.Column("operation", sa.String(length=128), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("response_status", sa.Integer, nullable=False),
        sa.Column("response_body", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.UniqueConstraint(
            "workload",
            "operation",
            "key",
            name="portal_idempotency_keys_workload_operation_key_key",
        ),
        sa.CheckConstraint(
            "request_hash ~ '^[0-9a-f]{64}$'",
            name="portal_idempotency_keys_hash_check",
        ),
        sa.CheckConstraint(
            "response_status BETWEEN 200 AND 299",
            name="portal_idempotency_keys_status_check",
        ),
        sa.CheckConstraint("key <> ''", name="portal_idempotency_keys_key_check"),
    )
    op.create_table(
        "portal_workload_scopes",
        sa.Column("identity_id", sa.Uuid(), nullable=False),
        sa.Column("scope", sa.String(length=32), nullable=False),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.PrimaryKeyConstraint("identity_id", "scope", name="portal_workload_scopes_pkey"),
        sa.CheckConstraint(
            "scope IN ('portal.read', 'portal.write', 'portal.admin')",
            name="portal_workload_scopes_scope_check",
        ),
    )


def downgrade() -> None:
    op.drop_table("portal_workload_scopes")
    op.drop_table("portal_idempotency_keys")
