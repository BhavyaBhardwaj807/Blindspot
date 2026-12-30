"""Add bounded calibration and append-only interpretation review records."""

import sqlalchemy as sa
from alembic import op

revision = "20261231_interpretation_review"
down_revision = "20261230_audit_reports"
branch_labels = None
depends_on = None


def base():
    return [
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    ]


def user(name):
    return sa.Column(name, sa.String(36), sa.ForeignKey("users.id"), nullable=False)


def interpretation():
    return sa.Column(
        "interpretation_id",
        sa.String(36),
        sa.ForeignKey("failure_interpretations.id"),
        nullable=False,
    )


def upgrade():
    op.create_table(
        "interpretation_calibrations",
        *base(),
        user("owner_id"),
        sa.Column("preview", sa.JSON(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("consecutive_failures", sa.Integer(), nullable=False),
        sa.Column("total_failures", sa.Integer(), nullable=False),
        sa.Column("stop_reason", sa.String(64)),
    )
    op.create_table(
        "interpretation_assignments",
        *base(),
        user("owner_id"),
        interpretation(),
        user("reviewer_id"),
        sa.UniqueConstraint(
            "interpretation_id", "reviewer_id", name="uq_interpretation_assignment"
        ),
    )
    op.create_table(
        "interpretation_reviews",
        *base(),
        user("owner_id"),
        user("reviewer_id"),
        interpretation(),
        sa.Column("stage", sa.String(24), nullable=False),
        sa.Column("blinded", sa.Boolean(), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("interpretation_reviews.id")),
    )
    for table in (
        "interpretation_calibrations",
        "interpretation_assignments",
        "interpretation_reviews",
    ):
        op.create_index(f"ix_{table}_owner_id", table, ["owner_id"])
    for table in ("interpretation_assignments", "interpretation_reviews"):
        op.create_index(f"ix_{table}_interpretation_id", table, ["interpretation_id"])
    op.create_index(
        "ix_interpretation_assignments_reviewer_id", "interpretation_assignments", ["reviewer_id"]
    )
    op.execute("""
      CREATE FUNCTION protect_interpretation_review() RETURNS trigger LANGUAGE plpgsql AS $$
      BEGIN RAISE EXCEPTION 'Interpretation reviews are immutable'; END; $$;
    """)
    op.execute("""
      CREATE TRIGGER interpretation_reviews_immutable BEFORE UPDATE OR DELETE ON interpretation_reviews
      FOR EACH ROW EXECUTE FUNCTION protect_interpretation_review();
    """)


def downgrade():
    op.drop_table("interpretation_reviews")
    op.execute("DROP FUNCTION protect_interpretation_review()")
    op.drop_table("interpretation_assignments")
    op.drop_table("interpretation_calibrations")
