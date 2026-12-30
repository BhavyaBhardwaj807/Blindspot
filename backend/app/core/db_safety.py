"""Fail closed before test setup, cleanup, seeding or migration writes."""

import os
import re

from sqlalchemy import text
from sqlalchemy.engine import make_url

PROTECTED_CLUSTER_IDS = {"7723338412022296944", "7723952469492001924"}
RESEARCH_SCHEMA = "phase31_86fca8ebb8c243c292b2bb3b3b9ce409"


def test_url():
    raw = os.environ.get("TEST_DATABASE_URL", "")
    expected = os.environ.get("BLINDSPOT_TEST_DATABASE_NAME", "")
    cluster = os.environ.get("BLINDSPOT_TEST_CLUSTER_ID", "")
    if not raw or not expected or not cluster or cluster in PROTECTED_CLUSTER_IDS:
        raise RuntimeError("An explicit disposable test database and cluster ID are required")
    url = make_url(raw)
    if (
        url.get_backend_name() != "postgresql"
        or url.database != expected
        or expected in {"postgres", "blindspot", "blindspot_research"}
        or url.query
    ):
        raise RuntimeError("Unsafe test database configuration")
    return url


def verify_test_connection(connection, *, allow_test_schema=False):
    url = test_url()
    row = connection.execute(
        text(
            "SELECT current_database(), current_schema(), system_identifier::text "
            "FROM pg_catalog.pg_control_system()"
        )
    ).one()
    name, schema, cluster = row
    expected = os.environ["BLINDSPOT_TEST_CLUSTER_ID"]
    if name != url.database or cluster != expected or cluster in PROTECTED_CLUSTER_IDS:
        raise RuntimeError("Test database identity mismatch")
    if schema == RESEARCH_SCHEMA or (
        schema != "public"
        and not (
            allow_test_schema
            and re.fullmatch(r"(phase5_|phase5_scale_|phase5_mvp_|test_)[a-f0-9]{32}", schema or "")
        )
    ):
        raise RuntimeError("Unsafe test schema")
    exists = connection.scalar(
        text("SELECT to_regnamespace(:schema) IS NOT NULL"), {"schema": RESEARCH_SCHEMA}
    )
    if exists:
        raise RuntimeError("Research schema is present in the test database")


def reject_protected_migrations(connection):
    cluster = connection.scalar(
        text("SELECT system_identifier::text FROM pg_catalog.pg_control_system()")
    )
    if cluster in PROTECTED_CLUSTER_IDS:
        raise RuntimeError("Migrations are disabled on protected research and local clusters")


def verify_demo_migration(connection):
    from app.core.config import get_settings

    settings = get_settings()
    if os.environ.get("BLINDSPOT_DEMO_MIGRATION") != "true" or settings.app_env != "production":
        return False
    settings.validate_deployment()
    name, schema, cluster = connection.execute(
        text(
            "SELECT current_database(), current_schema(), system_identifier::text "
            "FROM pg_control_system()"
        )
    ).one()
    if (
        name != "blindspot_demo"
        or schema != "public"
        or cluster in PROTECTED_CLUSTER_IDS
        or cluster != settings.demo_database_system_id
    ):
        raise RuntimeError("Demo migration target identity mismatch")
    return True


# Prevent pytest from collecting this helper as a test.
test_url.__test__ = False
