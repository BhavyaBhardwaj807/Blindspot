"""Attach local source metadata and persist audit datasets and experiment plans."""

import sqlalchemy as sa
from alembic import op

revision = "20261226_audit_planning"
down_revision = "20261225_immutable"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("policy_sources", sa.Column("local_document", sa.JSON()))
    op.alter_column("policy_sources", "url", existing_type=sa.Text(), nullable=True)
    op.add_column("policy_evidence", sa.Column("printed_page", sa.String(40)))
    op.create_table(
        "audit_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("version_id", sa.String(36), sa.ForeignKey("policy_versions.id"), nullable=False),
        sa.Column("dataset_id", sa.String(36), sa.ForeignKey("audit_records.id")),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.CheckConstraint(
            "(kind = 'dataset' AND dataset_id IS NULL) OR (kind = 'experiment' AND dataset_id IS NOT NULL)",
            name="ck_audit_record_kind",
        ),
    )
    op.create_index("ix_audit_records_owner_id", "audit_records", ["owner_id"])


def downgrade():
    op.drop_table("audit_records")
    op.drop_column("policy_evidence", "printed_page")
    # Keep local-only sources intact. PostgreSQL will reject this change if any exist.
    op.alter_column("policy_sources", "url", existing_type=sa.Text(), nullable=False)
    op.drop_column("policy_sources", "local_document")
