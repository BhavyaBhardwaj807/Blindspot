"""Read-only identity and inventory checks for the Windows launcher."""

import json
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.core.db_safety import RESEARCH_SCHEMA
from app.db.session import engine


def main():
    cluster = Path(sys.argv[1]).resolve()
    settings = get_settings()
    url = make_url(settings.database_url)
    if (
        (url.get_backend_name(), url.host, url.port, url.database)
        != ("postgresql", "127.0.0.1", 55447, "postgres")
        or settings.database_schema != RESEARCH_SCHEMA
        or settings.research_system_id != "7723338412022296944"
    ):
        raise RuntimeError("Unexpected research database configuration")
    settings.require_secret()
    if len(sys.argv) > 2 and sys.argv[2] == "--config-only":
        print("Configuration verified.")
        return
    with engine.connect() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        version, name, port, identity, schema = db.execute(
            text(
                "SELECT current_setting('server_version_num')::int, current_database(), "
                "inet_server_port(), "
                "system_identifier::text, current_schema() FROM pg_control_system()"
            )
        ).one()
        pid_lines = (cluster / "postmaster.pid").read_text().splitlines()
        # Check the local PID file and the connected server's system identifier.
        # data_directory is privileged, and PID timestamps can differ on Windows.
        if (
            len(pid_lines) < 4
            or not pid_lines[0].strip().isdigit()
            or int(pid_lines[0]) <= 0
            or Path(pid_lines[1]).resolve() != cluster
            or pid_lines[3].strip() != "55447"
        ):
            raise RuntimeError("Cluster PID file identity mismatch")
        if (
            port != 55447
            or name != "postgres"
            or identity != settings.research_system_id
            or schema != RESEARCH_SCHEMA
            or not 160000 <= version < 170000
        ):
            raise RuntimeError("Unexpected PostgreSQL identity")
        expected = {
            "users": 1,
            "arena_responses": 24,
            "failure_evaluations": 8,
            "audit_reports": 4,
            "failure_findings": 15,
        }
        counts = {table: db.scalar(text(f"SELECT count(*) FROM {table}")) for table in expected}
        if any(counts[t] < n for t, n in expected.items()):
            raise RuntimeError("Historical records are missing")
        revision = db.scalar(text("SELECT version_num FROM alembic_version"))
        if revision != "20261231_interpretation_review":
            raise RuntimeError("Unexpected schema revision")
        print(
            json.dumps(
                {
                    "database": name,
                    "schema": schema,
                    "version": version,
                    "system_identifier": identity,
                    "revision": revision,
                    "counts": counts,
                }
            )
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        code = getattr(exc.orig, "sqlstate", None) if isinstance(exc, DBAPIError) else None
        detail = f": {exc}" if type(exc) is RuntimeError else ""
        print(
            f"Read-only database verification failed ({type(exc).__name__}, SQLSTATE {code}{detail}). "
            "Check database configuration and cluster identity.",
            file=sys.stderr,
        )
        sys.exit(1)
