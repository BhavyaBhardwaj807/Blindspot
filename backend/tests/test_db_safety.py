"""Regression tests for fail-closed database isolation."""

from unittest.mock import Mock

import pytest

from app.core.db_safety import (
    RESEARCH_SCHEMA,
    reject_protected_migrations,
    verify_test_connection,
)
from app.core.db_safety import test_url as configured_test_url


def test_missing_test_identity_is_rejected(monkeypatch):
    for key in ("TEST_DATABASE_URL", "BLINDSPOT_TEST_DATABASE_NAME", "BLINDSPOT_TEST_CLUSTER_ID"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(RuntimeError):
        configured_test_url()


@pytest.mark.parametrize("cluster", ["7723338412022296944", "7723952469492001924"])
def test_protected_cluster_rejected_even_with_test_name(monkeypatch, cluster):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg://localhost/blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_DATABASE_NAME", "blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_CLUSTER_ID", cluster)
    with pytest.raises(RuntimeError):
        configured_test_url()
    connection = Mock()
    connection.scalar.return_value = cluster
    with pytest.raises(RuntimeError):
        reject_protected_migrations(connection)


@pytest.mark.parametrize(
    "name,schema,cluster",
    [
        ("blindspot_test", RESEARCH_SCHEMA, "12345"),
        ("blindspot_test", "public", "7723338412022296944"),
        ("postgres", "public", "12345"),
        ("blindspot_test", "unexpected", "12345"),
    ],
)
def test_connection_identity_mismatch_rejected(monkeypatch, name, schema, cluster):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg://localhost/blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_DATABASE_NAME", "blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_CLUSTER_ID", "12345")
    connection = Mock()
    connection.execute.return_value.one.return_value = (name, schema, cluster)
    with pytest.raises(RuntimeError):
        verify_test_connection(connection)


def test_historical_schema_presence_rejected(monkeypatch):
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg://localhost/blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_DATABASE_NAME", "blindspot_test")
    monkeypatch.setenv("BLINDSPOT_TEST_CLUSTER_ID", "12345")
    connection = Mock()
    connection.execute.return_value.one.return_value = ("blindspot_test", "public", "12345")
    connection.scalar.return_value = True
    with pytest.raises(RuntimeError):
        verify_test_connection(connection)
