"""Export read-only research data or restore it to a disposable demo database."""

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import DateTime, insert, select, text

from app.core.db_safety import PROTECTED_CLUSTER_IDS, RESEARCH_SCHEMA
from app.db import models  # noqa: F401
from app.db.session import Base, engine

TABLES = {
    "policies",
    "policy_versions",
    "policy_sources",
    "policy_evidence",
    "policy_rules",
    "audit_records",
    "audit_execution_units",
    "arena_runs",
    "arena_run_units",
    "arena_attempts",
    "arena_responses",
    "arena_usage",
    "arena_events",
    "failure_evaluations",
    "failure_interpretations",
    "failure_claims",
    "failure_checks",
    "failure_comparisons",
    "failure_findings",
    "failure_evidence",
    "failure_reviews",
    "failure_semantic_attempts",
    "interpretation_calibrations",
    "interpretation_reviews",
    "interpretation_assignments",
    "audit_reports",
    "policy_reviews",
}
SECRET = re.compile(
    r"(?i)(?:sk-(?:proj-|ant-)?[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{25,}|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    r"eyJ[a-zA-Z0-9_-]{15,}\.[a-zA-Z0-9_-]{15,}\.[a-zA-Z0-9_-]{10,})"
)
LOCAL = re.compile(r"(?i)(?<![a-z0-9])(?:[a-z]:[\\/](?!/)|/(?:Users|home|tmp|private)/)")
PRIVATE_KEYS = {
    "api_key",
    "password",
    "password_hash",
    "access_token",
    "authorization",
    "refresh_token",
    "secret",
    "client_secret",
    "local_path",
    "file_path",
    "lease_token",
    "storage_path",
    "stored_filename",
}


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(data):
    return hashlib.sha256(canonical(data).encode()).hexdigest()


def sanitize(value):
    if isinstance(value, dict):
        return {
            k: (None if k.casefold() in PRIVATE_KEYS else sanitize(v)) for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    if isinstance(value, str):
        if SECRET.search(value):
            raise ValueError("Potential secret in research data; export requires manual review")
        if LOCAL.search(value):
            return "[local path removed]"
    return value


def pseudonym(value):
    return str(uuid5(NAMESPACE_URL, "blindspot-demo-user:" + value))


def export(path):
    with engine.connect() as conn:
        conn.execute(text("SET TRANSACTION READ ONLY"))
        database, schema, cluster = conn.execute(
            text(
                "SELECT current_database(), current_schema(), system_identifier::text "
                "FROM pg_control_system()"
            )
        ).one()
        if cluster != "7723338412022296944" or schema != RESEARCH_SCHEMA or database != "postgres":
            raise RuntimeError("Source must be the verified permanent research schema")
        owners = set(conn.execute(text("SELECT DISTINCT owner_id FROM audit_records")).scalars())
        if len(owners) != 1:
            raise RuntimeError("Export requires explicit review of multiple research owners")
        owner = owners.pop()
        tables = {}
        user_ids = set()
        for table in Base.metadata.sorted_tables:
            if table.name not in TABLES:
                continue
            rows = []
            for row in conn.execute(select(table)).mappings():
                item = dict(row)
                for col in table.columns:
                    if col.foreign_keys and any(
                        fk.target_fullname == "users.id" for fk in col.foreign_keys
                    ):
                        if item[col.name] is not None:
                            user_ids.add(item[col.name])
                            item[col.name] = pseudonym(item[col.name])
                for key, value in item.items():
                    if key.casefold() in PRIVATE_KEYS:
                        item[key] = None
                    elif isinstance(value, datetime):
                        item[key] = value.isoformat()
                    else:
                        item[key] = sanitize(value)
                rows.append(item)
            tables[table.name] = sorted(rows, key=lambda r: r["id"])
        payload = {
            "format": 1,
            "source_revision": conn.scalar(text("SELECT version_num FROM alembic_version")),
            "source_schema": schema,
            "owner_id": pseudonym(owner),
            "user_ids": sorted(pseudonym(u) for u in user_ids | {owner}),
            "tables": tables,
            "provenance": "Read-only export of permanent research schema. User references pseudonymized; "
            "local paths and credential fields removed. Research IDs retained.",
        }
    envelope = {"sha256": digest(payload), "payload": payload}
    with path.open("x", encoding="utf-8") as out:
        out.write(canonical(envelope))
    print("Exported table counts:", {k: len(v) for k, v in tables.items()})


def restore(path, email, password):
    from app.auth.security import passwords
    from app.core.config import get_settings

    envelope = json.loads(path.read_text(encoding="utf-8"))
    data = envelope["payload"]
    if data["format"] != 1 or digest(data) != envelope["sha256"] or set(data["tables"]) != TABLES:
        raise RuntimeError("Invalid export integrity or table set")
    if not email or not password or len(password) < 12:
        raise RuntimeError("Set a demo email and a password of at least 12 characters")
    if get_settings().database_schema or get_settings().research_system_id:
        raise RuntimeError("Restore requires a separate database with public schema")
    with engine.begin() as conn:
        name, schema, cluster = conn.execute(
            text(
                "SELECT current_database(), current_schema(), system_identifier::text FROM pg_control_system()"
            )
        ).one()
        if (
            cluster in PROTECTED_CLUSTER_IDS
            or schema != "public"
            or name in {"postgres", "blindspot"}
        ):
            raise RuntimeError("Protected or unsuitable restore target")
        if conn.scalar(text("SELECT version_num FROM alembic_version")) != data["source_revision"]:
            raise RuntimeError("Target migration revision must match the source")
        for table in Base.metadata.sorted_tables:
            if conn.execute(select(table).limit(1)).first():
                raise RuntimeError("Restore target must be empty")
        users = Base.metadata.tables["users"]
        for user_id in data["user_ids"]:
            is_owner = user_id == data["owner_id"]
            conn.execute(
                insert(users).values(
                    id=user_id,
                    email=email if is_owner else "archived-" + user_id + "@invalid.example",
                    password_hash=passwords.hash(password) if is_owner else "!",
                    role="auditor",
                )
            )
        for table in Base.metadata.sorted_tables:
            if table.name not in TABLES:
                continue
            rows = data["tables"][table.name]
            # Self-referencing rows are inserted only after their parents.
            self_cols = [
                c.name
                for c in table.columns
                if any(fk.target_fullname == table.name + ".id" for fk in c.foreign_keys)
            ]
            pending = []
            for original in rows:
                row = dict(original)
                for col in table.columns:
                    if isinstance(col.type, DateTime) and row.get(col.name):
                        row[col.name] = datetime.fromisoformat(row[col.name])
                pending.append(row)
            inserted = set()
            while pending:
                ready = [
                    r for r in pending if all(not r.get(c) or r[c] in inserted for c in self_cols)
                ]
                if not ready:
                    raise RuntimeError("Unresolved self reference in " + table.name)
                for row in ready:
                    conn.execute(insert(table).values(**row))
                    inserted.add(row["id"])
                    pending.remove(row)
        for table in Base.metadata.sorted_tables:
            if table.name in TABLES:
                count = conn.scalar(
                    select(__import__("sqlalchemy").func.count()).select_from(table)
                )
                if count != len(data["tables"][table.name]):
                    raise RuntimeError("Restored count mismatch")
    print("Restored and verified demo research counts.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["export", "restore"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.action == "export":
        export(args.file)
    else:
        import os

        restore(
            args.file,
            os.environ.get("DEMO_VIEWER_EMAIL", ""),
            os.environ.get("DEMO_VIEWER_PASSWORD", ""),
        )


if __name__ == "__main__":
    main()
