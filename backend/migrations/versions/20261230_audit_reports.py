"""Persist scoped audit report snapshots."""

import sqlalchemy as sa
from alembic import op

revision = "20261230_audit_reports"
down_revision = "20261229_failure_evaluation"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "audit_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.UniqueConstraint("owner_id", "digest", name="uq_audit_report_snapshot"),
    )
    op.create_index("ix_audit_reports_owner_id", "audit_reports", ["owner_id"])
    op.execute("""
      CREATE FUNCTION protect_audit_report() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN
        RAISE EXCEPTION 'Audit reports are immutable';
      END;
      $$;
    """)
    op.execute("""
      CREATE TRIGGER audit_reports_immutable BEFORE UPDATE OR DELETE ON audit_reports
      FOR EACH ROW EXECUTE FUNCTION protect_audit_report()
    """)


def downgrade():
    op.drop_table("audit_reports")
    op.execute("DROP FUNCTION protect_audit_report()")
