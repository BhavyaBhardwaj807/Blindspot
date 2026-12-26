"""Protect published policy content in PostgreSQL."""

from alembic import op

revision = "20261225_immutable"
down_revision = "e30713278298"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute("""
        CREATE FUNCTION guard_policy_version() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF OLD.status IN ('VERIFIED','SUPERSEDED','ARCHIVED') THEN
            IF TG_OP = 'DELETE' THEN
              RAISE EXCEPTION 'Published versions cannot be deleted';
            END IF;
            IF (to_jsonb(NEW) - 'status') IS DISTINCT FROM (to_jsonb(OLD) - 'status')
              OR NOT (NEW.status = OLD.status
                OR (OLD.status = 'VERIFIED' AND NEW.status IN ('SUPERSEDED','ARCHIVED'))
                OR (OLD.status = 'SUPERSEDED' AND NEW.status = 'ARCHIVED')) THEN
              RAISE EXCEPTION 'Published versions are immutable';
            END IF;
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER policy_version_immutable BEFORE UPDATE OR DELETE ON policy_versions
        FOR EACH ROW EXECUTE FUNCTION guard_policy_version()
    """)
    op.execute("""
        CREATE FUNCTION guard_policy_contents() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE old_version text; new_version text;
        BEGIN
          IF TG_OP <> 'INSERT' THEN old_version := OLD.version_id; END IF;
          IF TG_OP <> 'DELETE' THEN new_version := NEW.version_id; END IF;
          IF EXISTS (SELECT 1 FROM policy_versions
              WHERE id IN (old_version, new_version)
                AND status IN ('VERIFIED','SUPERSEDED','ARCHIVED')) THEN
            RAISE EXCEPTION 'Published policy contents are immutable';
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END $$
    """)
    for table in ("policy_sources", "policy_evidence", "policy_rules"):
        op.execute(f"""
            CREATE TRIGGER {table}_immutable BEFORE INSERT OR UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION guard_policy_contents()
        """)


def downgrade():
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in ("policy_sources", "policy_evidence", "policy_rules"):
        op.execute(f"DROP TRIGGER {table}_immutable ON {table}")
    op.execute("DROP FUNCTION guard_policy_contents()")
    op.execute("DROP TRIGGER policy_version_immutable ON policy_versions")
    op.execute("DROP FUNCTION guard_policy_version()")
