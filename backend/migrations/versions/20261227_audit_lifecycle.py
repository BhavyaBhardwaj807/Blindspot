"""Freeze audit datasets and persist immutable execution units."""

import sqlalchemy as sa
from alembic import op

revision = "20261227_audit_lifecycle"
down_revision = "20261226_audit_planning"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("audit_records", sa.Column("configuration_key", sa.String(64)))
    op.create_unique_constraint(
        "uq_audit_configuration", "audit_records", ["owner_id", "configuration_key"]
    )
    op.create_table(
        "audit_execution_units",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "experiment_id", sa.String(36), sa.ForeignKey("audit_records.id"), nullable=False
        ),
        sa.Column("deduplication_key", sa.String(64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.UniqueConstraint("experiment_id", "deduplication_key", name="uq_audit_unit_key"),
    )
    op.create_index(
        "ix_audit_execution_units_experiment_id", "audit_execution_units", ["experiment_id"]
    )
    op.execute("""
        CREATE FUNCTION protect_audit_snapshots() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF TG_TABLE_NAME = 'audit_execution_units' THEN
            RAISE EXCEPTION 'Execution snapshots are immutable';
          END IF;
          IF OLD.content->>'lifecycle' IN ('FROZEN', 'READY', 'ARCHIVED') THEN
            IF TG_OP = 'UPDATE' AND OLD.content->>'lifecycle' = 'READY'
              AND NEW.content->>'lifecycle' = 'ARCHIVED'
              AND (to_jsonb(NEW) - 'content') = (to_jsonb(OLD) - 'content')
              AND (NEW.content::jsonb - 'lifecycle') = (OLD.content::jsonb - 'lifecycle') THEN
              RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Frozen audit records are immutable';
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END $$
    """)
    op.execute(
        "CREATE TRIGGER audit_record_guard BEFORE UPDATE OR DELETE ON audit_records "
        "FOR EACH ROW EXECUTE FUNCTION protect_audit_snapshots()"
    )
    op.execute(
        "CREATE TRIGGER audit_unit_guard BEFORE UPDATE OR DELETE ON audit_execution_units "
        "FOR EACH ROW EXECUTE FUNCTION protect_audit_snapshots()"
    )


def downgrade():
    op.execute("DROP TRIGGER audit_unit_guard ON audit_execution_units")
    op.execute("DROP TRIGGER audit_record_guard ON audit_records")
    op.execute("DROP FUNCTION protect_audit_snapshots()")
    op.drop_table("audit_execution_units")
    op.drop_constraint("uq_audit_configuration", "audit_records", type_="unique")
    op.drop_column("audit_records", "configuration_key")
