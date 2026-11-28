"""Add the Portal catalog and workflow tables.

Revision ID: 0003
Revises: 0002

Additive only: ``schema_meta`` and ``credentials`` stay unchanged. Columns
hold fictional pilot data (T1 contract). No person, contact or price fields.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _create_portal_table(resource: str, *items: sa.schema.SchemaItem) -> None:
    op.create_table(f"portal_{resource}", sa.Column("id", sa.Uuid(), primary_key=True), *items)


def _create_portal_directory(resource: str, role: str) -> None:
    _create_portal_table(
        resource,
        sa.Column("role", sa.String, nullable=False),
        sa.Column("label", sa.Text, nullable=False),
        sa.Column("region", sa.Text, nullable=False),
        sa.Column("data_source", sa.Text, nullable=False),
        sa.Column("legal_basis", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.CheckConstraint(f"role = '{role}'", name=f"portal_{resource}_role_check"),
        sa.CheckConstraint(
            "label <> '' AND region <> '' AND data_source <> ''",
            name=f"portal_{resource}_directory_text_check",
        ),
        sa.CheckConstraint(
            "legal_basis = 'platzhalter-bis-datenschutzpruefung' AND status = 'fiktiv'",
            name=f"portal_{resource}_pilot_check",
        ),
    )


def upgrade() -> None:
    _create_portal_directory("creators", "creator")
    _create_portal_directory("sellers", "seller")
    _create_portal_table(
        "products",
        sa.Column("seller_id", sa.Uuid(), sa.ForeignKey("portal_sellers.id"), nullable=False),
        sa.Column("label", sa.Text, nullable=False),
        sa.CheckConstraint("label <> ''", name="portal_products_label_check"),
    )
    _create_portal_table(
        "campaigns",
        sa.Column("product_id", sa.Uuid(), sa.ForeignKey("portal_products.id"), nullable=False),
        sa.Column("video_format", sa.String, nullable=False),
        sa.Column("sample_available", sa.Boolean, nullable=False),
        sa.CheckConstraint(
            "video_format IN ('portrait', 'landscape', 'square')",
            name="portal_campaigns_format_check",
        ),
    )
    _create_portal_table(
        "interests",
        sa.Column("campaign_id", sa.Uuid(), sa.ForeignKey("portal_campaigns.id"), nullable=False),
        sa.Column("creator_id", sa.Uuid(), sa.ForeignKey("portal_creators.id"), nullable=False),
    )
    _create_portal_table(
        "sample_requests",
        sa.Column("interest_id", sa.Uuid(), sa.ForeignKey("portal_interests.id"), nullable=False),
        sa.Column("quantity", sa.Integer, nullable=False),
        sa.CheckConstraint("quantity >= 1", name="portal_sample_requests_quantity_check"),
    )
    _create_portal_table(
        "decisions",
        sa.Column(
            "sample_request_id",
            sa.Uuid(),
            sa.ForeignKey("portal_sample_requests.id"),
            nullable=False,
        ),
        sa.Column("outcome", sa.String, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.UniqueConstraint(
            "sample_request_id",
            name="portal_decisions_sample_request_id_key",
        ),
        sa.UniqueConstraint("id", "outcome", name="portal_decisions_id_outcome_key"),
        sa.CheckConstraint(
            "outcome IN ('approved', 'rejected')",
            name="portal_decisions_outcome_check",
        ),
        sa.CheckConstraint("reason <> ''", name="portal_decisions_reason_check"),
    )
    _create_portal_table(
        "video_links",
        sa.Column("decision_id", sa.Uuid(), nullable=False),
        sa.Column("decision_outcome", sa.String, nullable=False, server_default="approved"),
        sa.Column("video_url", sa.Text, nullable=False),
        sa.ForeignKeyConstraint(
            ["decision_id", "decision_outcome"],
            ["portal_decisions.id", "portal_decisions.outcome"],
            name="portal_video_links_decision_fk",
        ),
        sa.CheckConstraint(
            "decision_outcome = 'approved'",
            name="portal_video_links_outcome_check",
        ),
        sa.CheckConstraint(
            "video_url LIKE 'https://example.invalid/%'", name="portal_video_links_url_check"
        ),
    )
    _create_portal_table(
        "feedback_items",
        sa.Column(
            "video_link_id",
            sa.Uuid(),
            sa.ForeignKey("portal_video_links.id"),
            nullable=False,
        ),
        sa.Column("note", sa.Text, nullable=False),
        sa.CheckConstraint("note <> ''", name="portal_feedback_items_note_check"),
    )


def downgrade() -> None:
    op.drop_table("portal_feedback_items")
    op.drop_table("portal_video_links")
    op.drop_table("portal_decisions")
    op.drop_table("portal_sample_requests")
    op.drop_table("portal_interests")
    op.drop_table("portal_campaigns")
    op.drop_table("portal_products")
    op.drop_table("portal_sellers")
    op.drop_table("portal_creators")
