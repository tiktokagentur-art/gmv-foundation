"""Persist the isolated Assignment Authority pilot."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assignment_pilot_lock",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.CheckConstraint("id = 1", name="assignment_pilot_single_lock"),
    )
    op.execute("INSERT INTO assignment_pilot_lock (id) VALUES (1)")
    op.create_table(
        "assignment_pilot_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("mandate", JSONB(), nullable=False),
        sa.Column("state", JSONB(), nullable=False),
    )
    op.create_table(
        "assignment_pilot_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("item_id", sa.Uuid(), sa.ForeignKey("assignment_pilot_items.id"), nullable=False),
        sa.Column("actor_id", sa.Uuid()),
        sa.Column("operation", sa.Text(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", JSONB(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("assignment_pilot_events")
    op.drop_table("assignment_pilot_items")
    op.drop_table("assignment_pilot_lock")
