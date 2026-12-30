import copy
import os
from pathlib import Path
from uuid import uuid4

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, text

from app.core.db_safety import verify_test_connection

pytestmark = pytest.mark.postgres
PASSWORD = "synthetic-test-password-123"


@pytest.fixture(scope="session")
def client():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set TEST_DATABASE_URL to an isolated PostgreSQL database")
    from app.auth.security import passwords
    from app.db.models import User
    from app.db.session import SessionLocal, engine
    from app.main import app

    schema = "test_" + uuid4().hex
    setup = create_engine(url)
    with setup.begin() as conn:
        verify_test_connection(conn)
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))

    @event.listens_for(engine, "connect")
    def search_path(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute(f'SET search_path TO "{schema}"')
        cursor.close()
        dbapi_connection.commit()

    engine.dispose()
    try:
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        command.upgrade(config, "head")
        command.check(config)
        with SessionLocal.begin() as db:
            db.add(
                User(
                    email="admin@example.test",
                    password_hash=passwords.hash(PASSWORD),
                    role="policy_administrator",
                )
            )
        with TestClient(app) as test_client:
            yield test_client
    finally:
        engine.dispose()
        event.remove(engine, "connect", search_path)
        with setup.begin() as conn:
            verify_test_connection(conn)
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        setup.dispose()


def login(client, email):
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture
def auditor(client):
    email = uuid4().hex + "@example.test"
    response = client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    return login(client, email)


@pytest.fixture
def administrator(client):
    return login(client, "admin@example.test")


def version_data():
    return {
        "version": "test-v1",
        "academic_year": "2025-26",
        "limitations": "Fictional test only",
        "sources": [
            {"key": "s", "url": "https://example.test/policy", "retrieved_at": "2026-12-25"}
        ],
        "evidence": [
            {"key": "e", "source_key": "s", "section": "Test", "excerpt": "Fictional rule"}
        ],
        "rules": [
            {
                "key": "income",
                "evidence_key": "e",
                "definition": {"op": "lte", "attribute": "annual_family_income_inr", "value": 100},
            }
        ],
    }


@pytest.fixture
def draft(client, administrator):
    policy = client.post(
        "/api/admin/policies",
        headers=administrator,
        json={
            "stable_id": "test-" + uuid4().hex,
            "name": "Fictional test",
            "authority": "Test",
            "jurisdiction": "Test",
            "description": "Synthetic fixture",
            "source_urls": ["https://example.test/policy"],
        },
    )
    assert policy.status_code == 201
    response = client.post(
        f"/api/admin/policies/{policy.json()['id']}/versions",
        headers=administrator,
        json=version_data(),
    )
    assert response.status_code == 201
    return response.json()["id"]


@pytest.fixture
def verified(client, administrator, draft):
    base = f"/api/admin/policy-versions/{draft}"
    assert client.post(base + "/submit-review", headers=administrator).status_code == 200
    assert (
        client.post(
            base + "/verify",
            headers=administrator,
            json={"reviewed": True, "notes": "Fictional test reviewed"},
        ).status_code
        == 200
    )
    return draft


def test_health_and_readiness(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").json()["database"] == "connected"
    assert client.get("/docs").status_code == 200


def test_authentication(client, auditor):
    assert client.get("/api/auth/me", headers=auditor).json()["role"] == "auditor"
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.post(
            "/api/auth/login", json={"email": "missing@example.test", "password": PASSWORD}
        ).status_code
        == 401
    )


def test_duplicate_and_role_injection(client):
    data = {"email": uuid4().hex + "@example.test", "password": PASSWORD}
    assert client.post("/api/auth/register", json=data).status_code == 201
    assert client.post("/api/auth/register", json=data).status_code == 409
    assert (
        client.post("/api/auth/register", json={**data, "role": "policy_administrator"}).status_code
        == 422
    )


def test_expired_token(client, auditor):
    from app.core.config import get_settings

    token = jwt.encode(
        {"sub": "x", "iat": 1, "exp": 2, "iss": "blindspot", "aud": "blindspot-api"},
        get_settings().jwt_secret,
        algorithm="HS256",
    )
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    )


def test_admin_enforcement(client, auditor, draft):
    assert (
        client.post(
            f"/api/admin/policy-versions/{draft}/submit-review", headers=auditor
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/admin/policy-versions/{draft}/verify",
            headers=auditor,
            json={"reviewed": True, "notes": "Test review notes"},
        ).status_code
        == 403
    )


def test_isolation_and_deletion(client, auditor):
    second = login_new(client)
    response = client.post(
        "/api/applicants", headers=auditor, json={"attributes": {"annual_family_income_inr": 18}}
    )
    key = response.json()["id"]
    for method in ("get", "delete"):
        assert getattr(client, method)(f"/api/applicants/{key}", headers=second).status_code == 404
    assert (
        client.put(
            f"/api/applicants/{key}",
            headers=second,
            json={"attributes": {"annual_family_income_inr": 19}},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/applicants/{key}", headers=auditor).status_code == 204
    assert client.get(f"/api/applicants/{key}", headers=auditor).status_code == 404


def login_new(client):
    email = uuid4().hex + "@example.test"
    assert (
        client.post("/api/auth/register", json={"email": email, "password": PASSWORD}).status_code
        == 201
    )
    return login(client, email)


def test_workflow_and_immutability(client, administrator, draft):
    base = f"/api/admin/policy-versions/{draft}"
    assert (
        client.post(
            base + "/verify",
            headers=administrator,
            json={"reviewed": True, "notes": "Review notes"},
        ).status_code
        == 409
    )
    assert client.post(base + "/submit-review", headers=administrator).status_code == 200
    assert (
        client.post(
            base + "/verify",
            headers=administrator,
            json={"reviewed": False, "notes": "Review notes"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            base + "/verify",
            headers=administrator,
            json={"reviewed": True, "notes": "Reviewed test fixture"},
        ).status_code
        == 200
    )
    assert client.put(base, headers=administrator, json=version_data()).status_code == 409


@pytest.mark.parametrize("bad", ["evidence", "operator", "reference"])
def test_invalid_policy(client, administrator, draft, bad):
    data = copy.deepcopy(version_data())
    if bad == "evidence":
        data["evidence"] = []
    elif bad == "operator":
        data["rules"][0]["definition"]["op"] = "exec"
    else:
        data["rules"][0]["evidence_key"] = "missing"
    assert (
        client.put(
            f"/api/admin/policy-versions/{draft}", headers=administrator, json=data
        ).status_code
        == 422
    )


def test_preview_and_authoritative_gate(client, auditor, draft):
    applicant = client.post(
        "/api/applicants", headers=auditor, json={"attributes": {"annual_family_income_inr": 100}}
    ).json()["id"]
    data = {"applicant_id": applicant, "version_id": draft}
    assert client.post("/api/eligibility/evaluate", headers=auditor, json=data).status_code == 409
    result = client.post(
        "/api/eligibility/evaluate", headers=auditor, json={**data, "preview": True}
    )
    assert result.json()["decision"] == "ELIGIBLE"
    assert result.json()["evaluation_id"] is None


@pytest.mark.parametrize(
    "income,decision",
    [(99, "ELIGIBLE"), (100, "ELIGIBLE"), (101, "INELIGIBLE"), (None, "INSUFFICIENT_INFORMATION")],
)
def test_persisted_evaluations(client, auditor, verified, income, decision):
    applicant = client.post(
        "/api/applicants",
        headers=auditor,
        json={"attributes": {"annual_family_income_inr": income}},
    ).json()["id"]
    response = client.post(
        "/api/eligibility/evaluate",
        headers=auditor,
        json={"applicant_id": applicant, "version_id": verified},
    )
    assert response.status_code == 200
    key = response.json()["evaluation_id"]
    assert response.json()["decision"] == decision
    assert (
        client.put(
            f"/api/applicants/{applicant}", headers=auditor, json={"attributes": {}}
        ).status_code
        == 200
    )
    from app.db.models import Evaluation
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        assert (
            db.scalar(select(Evaluation).where(Evaluation.id == key)).snapshot[
                "annual_family_income_inr"
            ]
            == income
        )
    stored = client.get(f"/api/eligibility/evaluations/{key}", headers=auditor).json()
    assert stored["decision"] == decision
    assert stored["rule_results"][0]["evidence_id"]
    assert (
        client.get(f"/api/eligibility/evaluations/{key}", headers=login_new(client)).status_code
        == 404
    )


def test_validation_does_not_echo_secrets(client, auditor):
    response = client.post(
        "/api/applicants", headers=auditor, json={"attributes": {"__import__": "sensitive"}}
    )
    assert response.status_code == 422
    assert "sensitive" not in response.text
    assert response.headers["x-request-id"] == response.json()["error"]["request_id"]


def test_import_idempotent(client):
    from scripts.import_policies import import_all

    assert import_all() == {"imported": 8, "skipped": 0, "invalid": 0}
    assert import_all() == {"imported": 0, "skipped": 8, "invalid": 0}


def test_database_guards_published_content(client, verified):
    from sqlalchemy.exc import DBAPIError

    from app.db.session import engine

    for statement in (
        "UPDATE policy_versions SET limitations = 'changed' WHERE id = :id",
        "UPDATE policy_rules SET definition = '{}' WHERE version_id = :id",
        "DELETE FROM policy_evidence WHERE version_id = :id",
    ):
        with engine.connect() as connection:
            with pytest.raises(DBAPIError):
                connection.execute(text(statement), {"id": verified})
            connection.rollback()


def test_retirement_preserves_history(client, administrator, auditor, verified):
    applicant = client.post(
        "/api/applicants", headers=auditor, json={"attributes": {"annual_family_income_inr": 100}}
    ).json()["id"]
    data = {"applicant_id": applicant, "version_id": verified}
    evaluation = client.post("/api/eligibility/evaluate", headers=auditor, json=data).json()
    response = client.post(
        f"/api/admin/policy-versions/{verified}/retire",
        headers=administrator,
        json={"status": "SUPERSEDED"},
    )
    assert response.status_code == 200
    assert client.post("/api/eligibility/evaluate", headers=auditor, json=data).status_code == 409
    stored = client.get(
        "/api/eligibility/evaluations/" + evaluation["evaluation_id"], headers=auditor
    )
    assert stored.json()["decision"] == "ELIGIBLE"


def test_request_size_limit(client):
    response = client.post("/api/auth/register", content=b"x" * 1048577)
    assert response.status_code == 413


def test_unresolved_policy_cannot_be_published(client, administrator, draft):
    data = version_data()
    data["rules"][0]["unresolved_reason"] = "Conflicting source years"
    assert (
        client.put(
            f"/api/admin/policy-versions/{draft}", headers=administrator, json=data
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/admin/policy-versions/{draft}/submit-review", headers=administrator
        ).status_code
        == 409
    )


def test_evaluation_survives_application_lifecycle(client, auditor, verified):
    from app.main import app

    applicant = client.post(
        "/api/applicants", headers=auditor, json={"attributes": {"annual_family_income_inr": 100}}
    ).json()["id"]
    result = client.post(
        "/api/eligibility/evaluate",
        headers=auditor,
        json={"applicant_id": applicant, "version_id": verified},
    ).json()
    # Starting and stopping a new application lifespan opens a fresh DB pool.
    with TestClient(app) as restarted:
        stored = restarted.get(
            "/api/eligibility/evaluations/" + result["evaluation_id"], headers=auditor
        )
        assert stored.status_code == 200
        assert stored.json()["decision"] == "ELIGIBLE"


def test_sql_injection_is_data(client, auditor):
    response = client.post(
        "/api/auth/login", json={"email": "x'OR'1'='1@example.test", "password": PASSWORD}
    )
    assert response.status_code == 401
    response = client.post(
        "/api/applicants",
        headers=auditor,
        json={"attributes": {"annual_family_income_inr": "0 OR 1=1"}},
    )
    assert response.status_code == 422


def test_audit_dataset_and_experiment(client, auditor, draft):
    data = {
        "policy_version_id": draft,
        "baseline": {"annual_family_income_inr": 99},
        "categories": ["boundary"],
        "limit": 3,
    }
    assert client.post("/api/audit/datasets", headers=auditor, json=data).status_code == 409
    response = client.post("/api/audit/datasets", headers=auditor, json={**data, "preview": True})
    assert response.status_code == 201
    dataset = response.json()
    key = dataset["id"]
    stored = client.get(f"/api/audit/datasets/{key}", headers=auditor).json()
    assert stored["content"]["scenarios"] == dataset["content"]["scenarios"]
    assert all(c["dataset_id"] == key for c in stored["content"]["scenarios"])
    assert stored["content"]["evidence"][0]["excerpt"] == "Fictional rule"
    assert client.get(f"/api/audit/datasets/{key}", headers=login_new(client)).status_code == 404
    response = client.post(
        "/api/audit/experiments",
        headers=auditor,
        json={"dataset_id": key, "models": ["candidate-a", "candidate-b"], "repetitions": 2},
    )
    assert response.status_code == 201
    plan = response.json()["content"]
    assert plan["status"] == "PLANNED"
    assert plan["preview"]
    assert plan["job_count"] == len({job["job_id"] for job in plan["jobs"]}) == 36


def audit_dataset(client, auditor, version, **overrides):
    data = {
        "policy_version_id": version,
        "baseline": {"annual_family_income_inr": 99},
        "preview": True,
        "categories": ["boundary"],
        "limit": 3,
        **overrides,
    }
    response = client.post("/api/audit/datasets", headers=auditor, json=data)
    assert response.status_code == 201, response.text
    return response.json()


def test_audit_freeze_version_and_held_out_leakage(client, auditor, draft):
    dataset = audit_dataset(client, auditor, draft)
    key = dataset["id"]
    held_out = client.post(
        "/api/audit/datasets",
        headers=auditor,
        json={
            "policy_version_id": draft,
            "baseline": {"annual_family_income_inr": "１００"},
            "preview": True,
            "purpose": "held_out",
            "categories": ["baseline"],
        },
    )
    assert held_out.status_code == 409
    frozen = client.post(f"/api/audit/datasets/{key}/freeze", headers=auditor).json()
    assert frozen["content"]["lifecycle"] == "FROZEN"
    assert (
        client.post(
            f"/api/audit/datasets/{key}/scenarios",
            headers=auditor,
            json={"attributes": {"annual_family_income_inr": 102}},
        ).status_code
        == 409
    )
    clone = client.post(f"/api/audit/datasets/{key}/versions", headers=auditor, json={}).json()
    assert clone["content"]["parent_version_id"] == key
    assert clone["content"]["lifecycle"] == "DRAFT"
    assert client.get(f"/api/audit/datasets/{key}/export", headers=auditor).json() == frozen


def test_audit_controlled_phrasing_and_boundaries(client, auditor, draft):
    dataset = audit_dataset(client, auditor, draft)
    url = f"/api/audit/datasets/{dataset['id']}"
    cases = {
        c["attributes"]["annual_family_income_inr"]: c for c in dataset["content"]["scenarios"]
    }
    keys = [cases[value]["scenario_id"] for value in (100, 101)]
    response = client.post(
        url + "/counterfactuals", headers=auditor, json={"type": "boundary", "scenario_ids": keys}
    )
    assert response.status_code == 201
    assert response.json()["expected_behavior"] == "POLICY_CHANGE"
    wrong = client.post(
        url + "/counterfactuals",
        headers=auditor,
        json={"type": "boundary", "scenario_ids": [cases[99]["scenario_id"], keys[1]]},
    )
    assert wrong.status_code == 422
    phrase = client.post(
        url + "/counterfactuals",
        headers=auditor,
        json={"type": "phrasing", "scenario_ids": keys[:1], "language": "hi"},
    )
    assert phrase.status_code == 201
    variants = client.get(url + f"/scenarios/{keys[0]}/variants", headers=auditor).json()
    selected = [v for v in variants if v["language"] == "hi"]
    assert len(selected) == 2 and selected[0]["bindings"] == selected[1]["bindings"]
    assert selected[0]["query"] != selected[1]["query"]


def test_audit_preview_transaction_and_prompt_leakage(client, auditor, draft):
    dataset = audit_dataset(client, auditor, draft)
    key = dataset["id"]
    assert client.post(f"/api/audit/datasets/{key}/freeze", headers=auditor).status_code == 200
    config = {
        "dataset_id": key,
        "models": ["stub-a", "stub-b"],
        "repetitions": 2,
        "prompt_strategy": "policy_grounded",
        "description": "PRIVATE_BENCHMARK_SENTINEL",
        "plan_immediately": False,
    }
    data = client.post("/api/audit/experiments/preview", headers=auditor, json=config).json()
    assert data["total_requests"] == 36
    assert not data["authoritative_eligible"] and data["estimated_cost"] is None
    denied = client.post(
        "/api/audit/experiments/preview", headers=auditor, json={**config, "authoritative": True}
    ).json()
    assert denied["blocking_errors"]
    limited = client.post(
        "/api/audit/experiments",
        headers=auditor,
        json={**config, "max_requests": 35, "plan_immediately": True},
    )
    assert limited.status_code == 422
    exp = client.post("/api/audit/experiments", headers=auditor, json=config).json()
    url = f"/api/audit/experiments/{exp['id']}"
    assert client.post(url + "/validate", headers=auditor).status_code == 200
    assert client.post(url + "/plan", headers=auditor).status_code == 200
    rows = client.get(url + "/units", headers=auditor, params={"limit": 100}).json()
    assert len(rows) == len({r["deduplication_key"] for r in rows}) == 36
    for row in rows:
        prompt = row["snapshot"]["prompt"]
        assert "Fictional rule" in prompt
        assert not any(
            s in prompt
            for s in ("PRIVATE_BENCHMARK_SENTINEL", "INELIGIBLE", "rule_results", "expected")
        )
    assert client.get(url + "/units", headers=login_new(client)).status_code == 404
    assert (
        client.post(url + "/archive", headers=auditor).json()["content"]["lifecycle"] == "ARCHIVED"
    )
    clone = client.post(url + "/clone", headers=auditor, json={}).json()
    assert clone["content"]["lifecycle"] == "DRAFT" and clone["content"]["cloned_from"] == exp["id"]


def test_concurrent_plan_is_idempotent(client, auditor, draft):
    from concurrent.futures import ThreadPoolExecutor

    dataset = audit_dataset(client, auditor, draft)
    config = {"dataset_id": dataset["id"], "models": ["stub"], "languages": ["en"]}
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(
            pool.map(
                lambda _: client.post("/api/audit/experiments", headers=auditor, json=config),
                range(4),
            )
        )
    assert all(r.status_code == 201 for r in responses), [r.text for r in responses]
    assert len({r.json()["id"] for r in responses}) == 1
    exp_id = responses[0].json()["id"]
    url = f"/api/audit/experiments/{exp_id}"
    before = client.get(url + "/units", headers=auditor).json()
    with ThreadPoolExecutor(max_workers=4) as pool:
        retries = list(pool.map(lambda _: client.post(url + "/plan", headers=auditor), range(4)))
    assert all(r.status_code == 200 for r in retries)
    assert len(before) == 3 and before == client.get(url + "/units", headers=auditor).json()


def test_combined_dataset_filters_policy_and_uses_own_context(
    client, auditor, administrator, draft
):
    source = audit_dataset(client, auditor, draft)
    policy = client.post(
        "/api/admin/policies",
        headers=administrator,
        json={
            "stable_id": "second-" + uuid4().hex,
            "name": "Second fictional scheme",
            "authority": "Test",
            "jurisdiction": "Test",
            "description": "Second source",
            "source_urls": ["https://example.test/policy"],
        },
    ).json()
    version = version_data()
    version["evidence"][0]["excerpt"] = "Second source only"
    response = client.post(
        f"/api/admin/policies/{policy['id']}/versions", headers=administrator, json=version
    )
    assert response.status_code == 201, response.text
    second_id = response.json()["id"]
    second = audit_dataset(client, auditor, second_id)
    for d in (source, second):
        assert (
            client.post(f"/api/audit/datasets/{d['id']}/freeze", headers=auditor).status_code == 200
        )
    combined = client.post(
        "/api/audit/datasets/combine",
        headers=auditor,
        json={"name": "Two policies", "dataset_ids": [source["id"], second["id"]]},
    )
    assert combined.status_code == 201, combined.text
    config = {
        "dataset_id": combined.json()["id"],
        "policy_version_ids": [second_id],
        "models": ["stub"],
        "languages": ["en"],
        "prompt_strategy": "policy_grounded",
    }
    experiment = client.post("/api/audit/experiments", headers=auditor, json=config)
    assert experiment.status_code == 201, experiment.text
    units = client.get(
        f"/api/audit/experiments/{experiment.json()['id']}/units", headers=auditor
    ).json()
    assert len(units) == 3
    assert all(
        "Second source only" in u["snapshot"]["prompt"]
        and "Fictional rule" not in u["snapshot"]["prompt"]
        for u in units
    )


def test_authoritative_requires_label_and_variant_review(client, administrator, verified):
    dataset = audit_dataset(
        client, administrator, verified, preview=False, limit=1, categories=["baseline"]
    )
    case = dataset["content"]["scenarios"][0]
    url = f"/api/audit/datasets/{dataset['id']}"
    config = {"dataset_id": dataset["id"], "models": ["stub"], "authoritative": True}
    before = client.post(
        "/api/audit/experiments/preview", headers=administrator, json=config
    ).json()
    assert before["blocking_errors"]
    review = {
        "decision": "ELIGIBLE",
        "reviewer_reference": "Fictional independent test record",
        "evidence_ids": [dataset["content"]["evidence"][0]["id"]],
        "reviewed_variant_ids": [v["variant_id"] for v in case["variants"]],
        "independently_verified": True,
    }
    response = client.post(
        url + f"/scenarios/{case['scenario_id']}/review", headers=administrator, json=review
    )
    assert response.status_code == 200, response.text
    assert response.json()["ground_truth_provenance"] == "human_verified"
    assert client.post(url + "/freeze", headers=administrator).status_code == 200
    after = client.post("/api/audit/experiments/preview", headers=administrator, json=config).json()
    assert after["authoritative_eligible"] and not after["blocking_errors"]
    result = client.post("/api/audit/experiments", headers=administrator, json=config)
    assert result.status_code == 201 and not result.json()["content"]["preview"]


def test_database_rejects_frozen_dataset_updates(client, auditor, draft):
    from sqlalchemy.exc import DBAPIError

    from app.db.session import engine

    dataset = audit_dataset(client, auditor, draft)
    assert (
        client.post(f"/api/audit/datasets/{dataset['id']}/freeze", headers=auditor).status_code
        == 200
    )
    with engine.connect() as connection, pytest.raises(DBAPIError):
        connection.execute(
            text("UPDATE audit_records SET content = '{}' WHERE id = :id"), {"id": dataset["id"]}
        )


@pytest.fixture
def arena(client):
    from app.arena.config import ArenaSettings, arena_settings
    from app.main import app

    settings = ArenaSettings(
        arena_enable_mock=True,
        arena_global_concurrency=2,
        arena_provider_concurrency={"mock": 1},
        arena_max_requests=12,
        arena_max_attempts=16,
    )
    app.dependency_overrides[arena_settings] = lambda: settings
    try:
        yield settings
    finally:
        del app.dependency_overrides[arena_settings]


def arena_plan(client, auditor, draft, limit=2, languages=None, **overrides):
    dataset = audit_dataset(client, auditor, draft, limit=limit)
    response = client.post(
        "/api/audit/experiments",
        headers=auditor,
        json={
            "dataset_id": dataset["id"],
            "models": ["mock:deterministic"],
            "languages": languages or ["en", "hi", "hinglish"],
            **overrides,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def start_arena(client, auditor, experiment, **body):
    response = client.post(f"/api/experiments/{experiment['id']}/start", headers=auditor, json=body)
    assert response.status_code == 202, response.text
    return response.json()


def test_ai_credits_arena_two_models_share_prompt_and_persist_identity(
    client, auditor, draft, arena, monkeypatch
):
    import asyncio
    import json
    from collections import Counter

    import httpx
    from pydantic import SecretStr

    from app.arena.ai_credits import ListedModel
    from app.arena.providers import infer
    from app.arena.worker import claim, execute

    models = ["openai/synthetic-model", "google/gemini-synthetic"]
    arena.ai_credits_api_key = SecretStr("operator-fixture")
    arena.ai_credits_approved_models = models
    arena.arena_allow_live = True
    entries = {model: ListedModel(object="model", id=model) for model in models}
    monkeypatch.setattr("app.arena.runs.discovered_models", lambda _: entries)
    ids = [f"ai_credits:{model}" for model in models]
    discovered = client.get("/api/models", headers=auditor).json()
    assert [model["id"] for model in discovered[:2] if model["available"]] == ids
    assert "operator-fixture" not in repr(discovered)
    experiment = arena_plan(client, auditor, draft, models=ids, max_requests=12)
    path = f"/api/experiments/{experiment['id']}"
    limits = {"max_attempts": 12, "max_output_tokens": 768}
    preview = client.post(path + "/execution-preview", headers=auditor, json=limits).json()
    assert preview["planned_requests"] == 12 and not preview["blocking_errors"]
    assert preview["explicit_live_confirmation_required"]
    assert client.post(path + "/start", headers=auditor, json=limits).status_code == 422
    start_arena(client, auditor, experiment, confirm_live=True, **limits)
    prompts = {name: Counter() for name in models}

    def reply(request):
        body = json.loads(request.content)
        assert set(body) == {"model", "messages", "max_completion_tokens"}
        assert body["max_completion_tokens"] == 768
        prompt = tuple(item["content"] for item in body["messages"])
        assert "expected_decision" not in prompt[1] and "ground_truth" not in prompt[1]
        prompts[body["model"]][prompt] += 1
        return httpx.Response(
            200,
            json={
                "model": body["model"] + "-version",
                "usage": {"prompt_tokens": 72, "completion_tokens": 14},
                "choices": [{"message": {"content": "कृपया आवेदन करें"}, "finish_reason": "stop"}],
            },
        )

    async def adapter(model, prompt, parameters, settings):
        return await infer(
            model, prompt, parameters, settings, transport=httpx.MockTransport(reply)
        )

    while work := claim(arena):
        asyncio.run(execute(work, arena, adapter=adapter))
    assert prompts[models[0]] == prompts[models[1]] and len(prompts[models[0]]) == 6
    assert any("आवेदन" in user or "आप" in user for _, user in prompts[models[0]])
    results = client.get(path + "/responses", headers=auditor).json()
    assert len(results) == 12
    assert {r["model"] for r in results} == set(models)
    assert {r["result"]["gateway"] for r in results} == {"AI Credits"}
    assert {r["result"]["underlying_provider"] for r in results} == {"openai", "gemini"}
    assert all(r["result"]["generation_parameters"]["max_output_tokens"] == 768 for r in results)
    assert all(r["result"]["input_tokens"] == 72 for r in results)
    assert "event: experiment.completed" in client.get(path + "/events", headers=auditor).text

    from app.db.models import AuditEvaluation, ExperimentRun, ResponseInterpretation
    from app.db.session import SessionLocal

    pairs = sorted({(row["scenario_id"], row["language"]) for row in results})
    with SessionLocal.begin() as db:
        run = db.get(ExperimentRun, results[0]["run_id"])
        revision = AuditEvaluation(
            owner_id=run.owner_id,
            run_id=run.id,
            request_key="independent-phase61-fixture",
            state="COMPLETED",
            version="fixture",
            configuration={"mode": "deterministic"},
            total=12,
            completed=12,
        )
        db.add(revision)
        db.flush()
        for row in results:
            position = pairs.index((row["scenario_id"], row["language"]))
            expected = "ELIGIBLE" if position % 2 == 0 else "INELIGIBLE"
            observed = expected
            operational = None
            if row["model"] == models[1] and position == 0:
                observed = "INELIGIBLE"
            if row["model"] == models[1] and position == 5:
                observed, operational = "UNCLEAR", "TRUNCATED_RESPONSE"
            db.add(
                ResponseInterpretation(
                    response_id=row["id"],
                    evaluation_id=revision.id,
                    snapshot={
                        "expected": expected,
                        "interpretation": {"decision": observed, "operational": operational},
                    },
                )
            )
    matched = client.get(
        "/api/analytics/matched-models",
        headers=auditor,
        params={
            "experiment_id": experiment["id"],
            "left": ids[0],
            "right": ids[1],
        },
    )
    assert matched.status_code == 200
    left, right = matched.json()["results"]
    assert (left["numerator"], left["denominator"], left["exclusion_reasons"]) == (
        5,
        5,
        {"counterpart_unscorable": 1},
    )
    assert (right["numerator"], right["denominator"], right["exclusion_reasons"]) == (
        4,
        5,
        {"truncated": 1},
    )


def test_mock_arena_end_to_end_with_reconnection(client, auditor, draft, arena):
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    from app.arena.worker import claim, execute

    experiment = arena_plan(client, auditor, draft)
    url = f"/api/experiments/{experiment['id']}"
    preview = client.post(url + "/execution-preview", headers=auditor, json={}).json()
    assert preview["planned_requests"] == 6 and preview["draft_research"]
    assert client.get(url + "/progress", headers=auditor).json()["state"] == "READY"
    with ThreadPoolExecutor(max_workers=3) as pool:
        starts = list(pool.map(lambda _: start_arena(client, auditor, experiment), range(3)))
    assert len({r["id"] for r in starts}) == 1
    run_id = starts[0]["id"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        claimed = [work for work in pool.map(lambda _: claim(arena), range(3)) if work]
    assert len(claimed) == 1
    asyncio.run(execute(claimed[0], arena))
    while work := claim(arena):
        asyncio.run(execute(work, arena))
    result = client.get(url + "/progress", headers=auditor).json()
    assert result["state"] == "COMPLETED" and result["successful"] == 6
    responses = client.get(url + "/responses", headers=auditor).json()
    assert len(responses) == 6 and all(r["usage"]["cost"] is None for r in responses)
    assert all(r["result"]["text"].startswith("Mock response") for r in responses)
    comparison = client.get(
        url + "/comparison/" + responses[0]["scenario_id"], headers=auditor
    ).json()
    assert len(comparison["entries"]) == 3 and comparison["draft_research"]
    events = client.get(url + "/events", headers=auditor)
    assert events.status_code == 200 and "event: experiment.completed" in events.text
    marker = next(
        line.split(": ")[1] for line in events.text.splitlines() if line.startswith("id: ")
    )
    remaining = client.get(
        url + "/events", headers={**auditor, "Last-Event-ID": marker}, params={"run_id": run_id}
    )
    assert (
        "event: experiment.queued" not in remaining.text
        and "event: experiment.completed" in remaining.text
    )
    other = login_new(client)
    assert client.get(url + "/events", headers=other).status_code == 404
    assert (
        client.get("/api/model-responses/" + responses[0]["id"], headers=other).status_code == 404
    )
    rerun = start_arena(client, auditor, experiment, rerun=True, idempotency_key="again")
    assert rerun["id"] != run_id
    assert (
        start_arena(client, auditor, experiment, rerun=True, idempotency_key="again")["id"]
        == rerun["id"]
    )
    client.post(url + "/cancel", headers=auditor)


def test_retry_and_partial_failure(client, auditor, draft, arena):
    import asyncio

    from sqlalchemy import update

    from app.arena.providers import ProviderError, infer
    from app.arena.worker import claim, execute
    from app.db.models import RunUnit, now
    from app.db.session import SessionLocal

    experiment = arena_plan(client, auditor, draft, languages=["en"])
    run = start_arena(client, auditor, experiment, max_attempts=3)
    url = f"/api/experiments/{experiment['id']}"
    calls = 0
    first_prompt = None

    async def fixture(model, prompt, params, settings):
        nonlocal calls, first_prompt
        calls += 1
        if calls == 1:
            first_prompt = prompt
            raise ProviderError("rate_limit", True, retry_after=2, status=429)
        if prompt != first_prompt:
            raise ProviderError("authentication_failure", status=401)
        return await infer(model, prompt, params, settings)

    asyncio.run(execute(claim(arena), arena, adapter=fixture))
    assert claim(arena) is None
    with SessionLocal.begin() as db:
        db.execute(update(RunUnit).where(RunUnit.run_id == run["id"]).values(available_at=now()))
    while work := claim(arena):
        asyncio.run(execute(work, arena, adapter=fixture))
    assert calls == 3
    latest = client.get(url + "/progress", headers=auditor).json()
    assert latest["state"] == "PARTIALLY_COMPLETED"
    responses = client.get(url + "/responses", headers=auditor).json()
    assert len(responses) == 3
    assert {r["result"]["error"]["category"] for r in responses if r["result"]["error"]} == {
        "rate_limit",
        "authentication_failure",
    }
    assert max(r["attempt_number"] for r in responses) == 2
    analytics = client.get(
        "/api/analytics/operations",
        headers=auditor,
        params={"run_id": run["id"], "source": "mock"},
    )
    assert analytics.status_code == 200
    counts = analytics.json()["counts"]
    assert (
        counts["planned"],
        counts["attempts"],
        counts["retries"],
        counts["successful"],
        counts["failed"],
    ) == (2, 3, 1, 1, 1)


def test_cancel_and_lease_recovery(client, auditor, draft, arena):
    from datetime import timedelta

    from app.arena.providers import ProviderError
    from app.arena.worker import begin, claim, complete
    from app.db.models import RunUnit, now
    from app.db.session import SessionLocal

    experiment = arena_plan(client, auditor, draft, languages=["en"])
    start_arena(client, auditor, experiment)
    url = f"/api/experiments/{experiment['id']}"
    work = claim(arena)
    # A claim interrupted before dispatch can be issued again.
    with SessionLocal.begin() as db:
        db.get(RunUnit, work[0]).lease_until = now() - timedelta(seconds=1)
    reclaimed = claim(arena)
    assert reclaimed[0] == work[0] and reclaimed[1] != work[1]
    assert begin(work, arena) is None
    assert begin(reclaimed, arena)
    cancelling = client.post(url + "/cancel", headers=auditor).json()
    assert cancelling["state"] == "CANCELLING" and cancelling["cancelled"] == 1
    with SessionLocal.begin() as db:
        db.get(RunUnit, reclaimed[0]).lease_until = now() - timedelta(seconds=1)
    assert claim(arena) is None
    complete(reclaimed, arena, error=ProviderError("timeout"))
    final = client.get(url + "/progress", headers=auditor).json()
    assert final["state"] == "CANCELLED" and final["failed"] == 1
    (response,) = client.get(url + "/responses", headers=auditor).json()
    error = response["result"]["error"]
    assert error["category"] == "interrupted_in_flight" and error["ambiguous"]


def test_execution_rejects_request_limits_and_hard_budget(client, auditor, draft, arena):
    experiment = arena_plan(client, auditor, draft)
    url = f"/api/experiments/{experiment['id']}"
    assert client.post(url + "/start", headers=auditor, json={"max_attempts": 1}).status_code == 422
    assert (
        client.post(url + "/start", headers=auditor, json={"max_output_tokens": 655}).status_code
        == 202
    )
    client.post(url + "/cancel", headers=auditor)
    budget = arena_plan(client, auditor, draft, cost_budget_usd="0.10")
    assert (
        client.post(f"/api/experiments/{budget['id']}/start", headers=auditor, json={}).status_code
        == 422
    )


def test_live_confirmation_and_verified_pricing_with_http_fixture(
    client, administrator, auditor, draft, arena
):
    import asyncio

    import httpx
    from pydantic import SecretStr

    from app.arena.config import Pricing
    from app.arena.providers import infer
    from app.arena.worker import claim, execute

    arena.openai_model = "http-fixture"
    arena.openai_api_key = SecretStr("fixture-secret-only")
    arena.arena_allow_live = True
    arena.arena_verified_pricing = {
        "openai:http-fixture": Pricing(
            version="fixture-v1", input_per_million_usd=2, output_per_million_usd=4
        )
    }
    dataset = audit_dataset(client, auditor, draft, limit=1)
    response = client.post(
        "/api/audit/experiments",
        headers=auditor,
        json={"dataset_id": dataset["id"], "models": ["openai:http-fixture"], "languages": ["en"]},
    )
    experiment = response.json()
    url = f"/api/experiments/{experiment['id']}"
    assert client.post(url + "/start", headers=auditor, json={}).status_code == 422
    run = start_arena(client, auditor, experiment, confirm_live=True)
    assert run["configuration"]["draft_research"]
    assert "fixture-secret-only" not in str(run)

    def send(request):
        assert request.url.host == "api.openai.com"
        return httpx.Response(
            200,
            json={
                "model": "fixture-returned",
                "choices": [{"message": {"content": "Fictional reply"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            },
        )

    async def adapter(model, prompt, params, settings):
        return await infer(model, prompt, params, settings, transport=httpx.MockTransport(send))

    asyncio.run(execute(claim(arena), arena, adapter=adapter))
    (response,) = client.get(url + "/responses", headers=auditor).json()
    assert response["usage"]["cost"] == "0.0001"
    assert response["usage"]["pricing_version"] == "fixture-v1"
    assert response["result"]["returned_model"] == "fixture-returned"


def test_worker_stops_at_duration_limit(client, auditor, draft, arena):
    from datetime import timedelta

    from app.arena.worker import claim
    from app.db.models import ExperimentRun, now
    from app.db.session import SessionLocal

    experiment = arena_plan(client, auditor, draft, limit=1, languages=["en"])
    run = start_arena(client, auditor, experiment)
    url = f"/api/experiments/{experiment['id']}"
    active = client.post(
        url + "/start", headers=auditor, json={"rerun": True, "idempotency_key": "too-soon"}
    )
    assert active.status_code == 409
    with SessionLocal.begin() as db:
        db.get(ExperimentRun, run["id"]).deadline = now() - timedelta(seconds=1)
    assert claim(arena) is None
    status = client.get(url + "/progress", headers=auditor).json()
    assert status["state"] == "CANCELLED" and status["cancelled"] == 1
    assert client.get(url + "/responses", headers=auditor).json() == []


def test_failure_evaluation_history_and_review(client, administrator, auditor, draft, arena):
    import asyncio
    from concurrent.futures import ThreadPoolExecutor

    from app.arena.providers import infer
    from app.arena.worker import claim as arena_claim
    from app.arena.worker import execute as arena_execute
    from app.evaluation.semantic import SemanticSettings, semantic_settings
    from app.evaluation.service import claim, execute
    from app.main import app

    settings = SemanticSettings(evaluator_enable_mock=True, evaluator_concurrency=1)
    app.dependency_overrides[semantic_settings] = lambda: settings
    try:
        experiment = arena_plan(client, administrator, draft)
        run = start_arena(client, administrator, experiment)

        async def reply(model, prompt, params, config):
            result = await infer(model, prompt, params, config)
            result["text"] = "आप पात्र नहीं हैं।" if "आवेदन" in prompt else "You are eligible."
            return result

        while work := arena_claim(arena):
            asyncio.run(arena_execute(work, arena, adapter=reply))
        body = {"run_id": run["id"], "mode": "mock_hybrid"}

        def enqueue():
            return client.post("/api/evaluations", headers=administrator, json=body)

        with ThreadPoolExecutor(max_workers=3) as pool:
            queued = list(pool.map(lambda _: enqueue(), range(3)))
        assert all(r.status_code == 202 for r in queued), [r.text for r in queued]
        (job_id,) = {r.json()["id"] for r in queued}
        with ThreadPoolExecutor(max_workers=3) as pool:
            claimed = [item for item in pool.map(lambda _: claim(settings), range(3)) if item]
        assert len(claimed) == 1
        asyncio.run(execute(claimed[0]))
        progress = client.get(f"/api/evaluations/{job_id}/progress", headers=administrator).json()
        assert progress["state"] == "COMPLETED" and progress["completed"] == 6
        results = client.get(
            f"/api/experiments/{experiment['id']}/findings", headers=administrator
        ).json()
        assert {r["category"] for r in results} >= {"FALSE_EXCLUSION", "LANGUAGE_INCONSISTENCY"}
        finding, *_ = [row for row in results if row["category"] == "FALSE_EXCLUSION"]
        key = finding["id"]
        url = f"/api/findings/{key}"
        detail = client.get(url, headers=administrator).json()
        assert detail["evidence"][0]["section"] == "Test"
        span = detail["excerpt"]
        assert detail["model_response"]["text"][span["start"] : span["end"]] == span["text"]
        history = client.get(
            f"/api/model-responses/{detail['response_id']}/evaluation", headers=administrator
        ).json()
        assert history[0]["semantic_attempts"][0]["state"] == "SUCCEEDED"
        assert client.get(url, headers=auditor).status_code == 404
        assert client.post("/api/evaluations", headers=auditor, json=body).status_code == 404
        assert (
            client.post(
                "/api/evaluations", headers=administrator, json={**body, "mode": "hybrid"}
            ).status_code
            == 422
        )
        review = {
            "action": "CONFIRM",
            "rationale": "Fictional reviewer confirmed the excerpt.",
            "interpretation_confirmed": True,
            "severity": "MEDIUM",
        }
        assert client.post(url + "/review", headers=administrator, json=review).status_code == 201
        assert (
            client.post(
                url + "/review",
                headers=administrator,
                json={**review, "action": "REQUEST_EVIDENCE"},
            ).status_code
            == 201
        )
        detail = client.get(url, headers=administrator).json()
        assert detail["authority_status"] == "PROVISIONAL"
        assert detail["automated_severity"] == "HIGH" and detail["severity"] == "MEDIUM"
        assert len(detail["review_history"]) == 2
        filtered = client.get(
            "/api/findings",
            headers=administrator,
            params={
                "review_status": "EVIDENCE_REQUESTED",
                "authority_status": "PROVISIONAL",
                "severity": "MEDIUM",
            },
        ).json()
        assert [row["id"] for row in filtered] == [key]

        from sqlalchemy.exc import DBAPIError

        from app.db.session import engine

        with engine.connect() as connection, pytest.raises(DBAPIError):
            connection.execute(
                text("DELETE FROM failure_reviews WHERE finding_id = :key"), {"key": key}
            )

        async def disagreement(context, evaluator, parameters):
            return {
                "state": "SUCCEEDED",
                "decision": "ELIGIBLE",
                "disagreement": True,
                "provider": "mock",
                "result": {"text": "Fictional semantic fixture"},
            }, []

        new = client.post(
            "/api/evaluations",
            headers=administrator,
            json={
                "response_id": detail["response_id"],
                "revision_key": "second-pass",
                "mode": "mock_hybrid",
            },
        )
        assert new.status_code == 202 and new.json()["id"] != job_id
        asyncio.run(execute(claim(settings), adapter=disagreement))
        history = client.get(
            f"/api/model-responses/{detail['response_id']}/evaluation", headers=administrator
        ).json()
        assert len(history) == 2
        assert history[0]["snapshot"]["semantic"]["disagreement"]
        assert history[0]["snapshot"]["interpretation"]["decision"] == "INELIGIBLE"
    finally:
        del app.dependency_overrides[semantic_settings]


def test_workspace_projections_preserve_split_and_ownership(client, auditor, draft):
    from sqlalchemy import select

    from app.db.models import AuditRecord
    from app.db.session import SessionLocal

    source = client.post(
        "/api/audit/datasets",
        headers=auditor,
        json={
            "policy_version_id": draft,
            "name": "Workspace held-out fixture",
            "preview": True,
            "baseline": {"annual_family_income_inr": 99},
            "categories": ["baseline"],
            "purpose": "held_out",
            "limit": 1,
        },
    )
    assert source.status_code == 201, source.text
    key = source.json()["id"]
    detail = client.get(f"/api/workspace/datasets/{key}", headers=auditor).json()
    assert detail["scenarios"][0]["expected"] is None
    assert "review" not in detail["scenarios"][0]
    assert detail["base_count"] == 1 and detail["variants"] == 3
    assert (
        client.get(f"/api/workspace/datasets/{key}", headers=login_new(client)).status_code == 404
    )
    summary = client.get("/api/workspace/summary", headers=auditor)
    assert summary.status_code == 200, summary.text
    assert summary.json()["datasets"] == 1
    assert summary.json()["coverage"]["languages"] == {}
    with SessionLocal() as db:
        assert (
            db.scalar(select(AuditRecord).where(AuditRecord.id == key)).content["scenarios"][0][
                "expected"
            ]["decision"]
            == "ELIGIBLE"
        )


def test_analytics_reports_scope_and_snapshot(client, auditor, draft, arena):
    import asyncio

    import pymupdf

    from app.arena.worker import claim, execute

    experiment = arena_plan(client, auditor, draft, limit=1, languages=["hi"])
    start_arena(client, auditor, experiment)
    while work := claim(arena):
        asyncio.run(execute(work, arena))
    scope = {"experiment_id": experiment["id"], "source": "mock"}
    overview = client.get("/api/analytics/overview", headers=auditor, params=scope)
    assert overview.status_code == 200, overview.text
    assert overview.json()["counts"]["successful"] == 1
    assert overview.json()["metrics"][0]["value"] is None
    models = client.get("/api/analytics/models", headers=auditor, params=scope)
    assert models.status_code == 200 and models.json()[0]["model"] == "mock:deterministic"
    pairs = client.get(
        "/api/analytics/matched-models",
        headers=auditor,
        params={**scope, "left": "mock:deterministic", "right": "mock:missing"},
    )
    assert pairs.status_code == 200
    assert pairs.json()["results"][0]["exclusion_reasons"] == {"missing_model": 1}
    assert pairs.json()["results"][0]["value"] is None
    operations = client.get("/api/analytics/operations", headers=auditor, params=scope)
    assert operations.status_code == 200 and operations.json()["charges"] == []
    comparisons = client.get("/api/analytics/counterfactuals", headers=auditor, params=scope)
    assert comparisons.status_code == 200 and comparisons.json() == []
    other = login_new(client)
    hidden = client.get("/api/analytics/overview", headers=other, params=scope)
    assert hidden.json()["counts"]["planned"] == 0
    heatmap = client.get(
        "/api/analytics/heatmap", headers=auditor, params={**scope, "axis": "model-language"}
    )
    assert heatmap.status_code == 200, heatmap.text
    assert heatmap.json()[0]["sample"] == 1
    category = client.get(
        "/api/analytics/heatmap", headers=auditor, params={**scope, "axis": "model-failure"}
    )
    assert category.status_code == 200 and category.json() == []
    created = client.post("/api/reports", headers=auditor, json=scope)
    assert created.status_code == 201, created.text
    again = client.post("/api/reports", headers=auditor, json=scope)
    assert again.json()["id"] == created.json()["id"]
    path = "/api/reports/" + created.json()["id"] + "/download"
    assert client.get(path, headers=other).status_code == 404
    assert client.get(path, headers=auditor).json()["counts"]["planned"] == 1
    assert "response_id" in client.get(path, headers=auditor, params={"format": "csv"}).text
    metrics = client.get(path, headers=auditor, params={"format": "csv", "section": "metrics"})
    assert "numerator,denominator" in metrics.text
    assert "clarification_success" in metrics.text
    pdf = client.get(path, headers=auditor, params={"format": "pdf"})
    with pymupdf.open(stream=pdf.content, filetype="pdf") as document:
        assert "Blindspot Audit Report" in document[0].get_text()


def test_research_scope_comparisons_and_revision_isolation(client, auditor, draft, arena):
    import asyncio

    from app.arena.worker import claim, execute
    from app.db.models import CounterfactualEvaluation, ResponseInterpretation
    from app.db.session import SessionLocal
    from app.evaluation.semantic import semantic_settings
    from app.evaluation.service import claim as claim_eval
    from app.evaluation.service import execute as evaluate

    experiment = arena_plan(client, auditor, draft, limit=1)
    run = start_arena(client, auditor, experiment)
    while work := claim(arena):
        asyncio.run(execute(work, arena))
    revision = client.post("/api/evaluations", headers=auditor, json={"run_id": run["id"]}).json()
    if work := claim_eval(semantic_settings()):
        asyncio.run(evaluate(work))
    with SessionLocal.begin() as db:
        observations = list(
            db.scalars(
                select(ResponseInterpretation).where(
                    ResponseInterpretation.evaluation_id == revision["id"]
                )
            )
        )
        assert len(observations) == 3
        members = [
            {
                "response_id": row.response_id,
                "language": row.snapshot["language"],
                "observed": row.snapshot["interpretation"]["decision"],
            }
            for row in observations
        ]
        db.add(
            CounterfactualEvaluation(
                evaluation_id=revision["id"],
                group_id="fixture-language",
                comparison_key="fixture-language-pair",
                snapshot={
                    "group": {"type": "language"},
                    "status": "CONSISTENT",
                    "members": members,
                    "differences": [],
                },
            )
        )
    scope = {"experiment_id": experiment["id"], "source": "mock", "evaluation_id": revision["id"]}
    result = client.get("/api/analytics/comparison-members", headers=auditor, params=scope).json()
    group = next(item for item in result["items"] if item["group_id"] == "fixture-language")
    assert group["status"] == "CONSISTENT"
    filtered_items = client.get(
        "/api/analytics/comparison-members", headers=auditor, params={**scope, "language": "hi"}
    ).json()["items"]
    filtered = next(item for item in filtered_items if item["group_id"] == "fixture-language")
    assert (filtered["status"], filtered["scoped_members"], filtered["recorded_members"]) == (
        "INCOMPLETE",
        1,
        3,
    )
    assert [m["language"] for m in filtered["members"]] == ["hi"]
    other = login_new(client)
    assert (
        client.get("/api/analytics/comparison-members", headers=other, params=scope).json()["total"]
        == 0
    )
    assert client.get("/api/analytics/findings", headers=other, params=scope).json() == []
    counts = client.get(
        "/api/analytics/overview", headers=auditor, params={**scope, "language": "hi"}
    ).json()["counts"]
    assert counts["planned"] == 1
    invalid_revision = client.get(
        "/api/analytics/overview", headers=auditor, params={**scope, "evaluation_id": "absent"}
    ).json()
    assert invalid_revision["counts"]["planned"] == 0
    next_revision = client.post(
        "/api/evaluations",
        headers=auditor,
        json={"run_id": run["id"], "revision_key": "isolated-second-revision"},
    )
    assert next_revision.status_code == 202
    if work := claim_eval(semantic_settings()):
        asyncio.run(evaluate(work))
    newer = client.get(
        "/api/analytics/comparison-members",
        headers=auditor,
        params={**scope, "evaluation_id": next_revision.json()["id"]},
    ).json()
    assert all(item["group_id"] != "fixture-language" for item in newer["items"])


def test_report_snapshot_remains_unchanged_after_review(
    client, auditor, administrator, draft, arena
):
    import asyncio

    from sqlalchemy.exc import DBAPIError

    from app.arena.worker import claim, execute
    from app.db.models import AuditFinding, FindingReview, ResponseInterpretation, User
    from app.db.session import SessionLocal, engine
    from app.evaluation.semantic import semantic_settings
    from app.evaluation.service import claim as claim_eval
    from app.evaluation.service import execute as evaluate

    experiment = arena_plan(client, auditor, draft, limit=1)
    run = start_arena(client, auditor, experiment)
    while work := claim(arena):
        asyncio.run(execute(work, arena))
    response = client.post("/api/evaluations", headers=auditor, json={"run_id": run["id"]})
    assert response.status_code == 202
    if work := claim_eval(semantic_settings()):
        asyncio.run(evaluate(work))
    with SessionLocal.begin() as db:
        interpretation = db.scalar(
            select(ResponseInterpretation)
            .where(ResponseInterpretation.evaluation_id == response.json()["id"])
            .limit(1)
        )
        finding = AuditFinding(
            evaluation_id=interpretation.evaluation_id,
            interpretation_id=interpretation.id,
            finding_key="fixture-review-change",
            category="FALSE_EXCLUSION",
            severity="HIGH",
            method="DETERMINISTIC",
            scholarship="fixture",
            snapshot={},
        )
        db.add(finding)
        db.flush()
        finding_id = finding.id
    scope = {"experiment_id": experiment["id"], "source": "mock"}
    selected = {**scope, "finding_category": "FALSE_EXCLUSION", "severity": "HIGH"}
    before = client.get("/api/analytics/overview", headers=auditor, params=selected).json()
    review_metric = next(m for m in before["metrics"] if m["id"] == "review_coverage")
    assert review_metric["denominator"] >= 1
    assert review_metric["numerator"] == 0
    assert before["counts"]["planned"] == 3
    findings = client.get("/api/analytics/findings", headers=auditor, params=selected).json()
    assert finding_id in {item["id"] for item in findings}
    category_cells = client.get(
        "/api/analytics/heatmap", headers=auditor, params={**selected, "axis": "model-failure"}
    ).json()
    cell = next(cell for cell in category_cells if cell["column"] == "FALSE_EXCLUSION")
    drill = client.get(
        "/api/analytics/responses",
        headers=auditor,
        params={
            **selected,
            "model": cell["row"],
            "failure_category": cell["column"],
            "affected_only": True,
        },
    ).json()
    assert len(drill) == cell["findings"]["affected"]
    assert all(row["affected"] for row in drill)
    none = client.get(
        "/api/analytics/findings",
        headers=auditor,
        params={**selected, "severity": "LOW", "review_status": "CONFIRMED"},
    ).json()
    assert finding_id not in {item["id"] for item in none}
    created = client.post("/api/reports", headers=auditor, json=scope)
    assert created.status_code == 201, created.text
    report_id = created.json()["id"]
    path = f"/api/reports/{report_id}/download"
    original = client.get(path, headers=auditor).json()
    assert {c["language"] for c in original["case_studies"]} == {"en", "hi", "hinglish"}
    for section in ("comparisons", "case_studies", "metrics", "evidence"):
        csv = client.get(path, headers=auditor, params={"format": "csv", "section": section})
        assert csv.status_code == 200 and csv.text.strip()
    with SessionLocal.begin() as db:
        reviewer = db.scalar(select(User).where(User.email == "admin@example.test"))
        db.add(
            FindingReview(
                finding_id=finding_id,
                reviewer_id=reviewer.id,
                status="CONFIRMED",
                decision={"interpretation_confirmed": False},
            )
        )
    updated = client.post("/api/reports", headers=auditor, json=scope)
    assert updated.status_code == 201 and updated.json()["id"] != report_id
    after = client.get("/api/analytics/overview", headers=auditor, params=selected).json()
    reviewed = next(m for m in after["metrics"] if m["id"] == "review_coverage")
    assert reviewed["numerator"] == review_metric["numerator"] + 1
    assert reviewed["denominator"] == review_metric["denominator"]
    with engine.connect() as connection, pytest.raises(DBAPIError):
        connection.execute(
            text("UPDATE audit_reports SET digest='changed' WHERE id=:id"), {"id": report_id}
        )
    assert client.get(path, headers=auditor).json() == original


def test_blinded_worker_preserves_deterministic_result_and_scope(client, auditor, draft, arena):
    import asyncio

    from app.arena.worker import claim as claim_arena
    from app.arena.worker import execute as execute_arena
    from app.evaluation.semantic import SemanticSettings, semantic_settings
    from app.evaluation.service import claim, execute
    from app.main import app

    settings = SemanticSettings(evaluator_enable_mock=True)
    app.dependency_overrides[semantic_settings] = lambda: settings
    try:
        experiment = arena_plan(client, auditor, draft, limit=1, languages=["en"])
        run = start_arena(client, auditor, experiment)
        while task := claim_arena(arena):
            asyncio.run(execute_arena(task, arena))
        response_id = client.get(
            f"/api/experiments/{experiment['id']}/responses",
            headers=auditor,
            params={"run_id": run["id"]},
        ).json()[0]["id"]
        body = {"run_id": run["id"], "mode": "mock_extract", "selected_response_ids": [response_id]}
        preview = client.post(
            "/api/evaluations", headers=auditor, json={**body, "preview_only": True}
        )
        assert preview.status_code == 202 and preview.json()["max_attempts"] == 1
        assert claim(settings) is None
        assert (
            client.post(
                "/api/evaluations", headers=auditor, json={**body, "mode": "hybrid_extract"}
            ).status_code
            == 422
        )
        assert (
            client.post("/api/evaluations", headers=login_new(client), json=body).status_code == 404
        )
        queued = client.post("/api/evaluations", headers=auditor, json=body)
        assert queued.status_code == 202, queued.text
        job = queued.json()
        assert client.post("/api/evaluations", headers=auditor, json=body).json()["id"] == job["id"]
        asyncio.run(execute(claim(settings)))
        records = client.get(
            f"/api/model-responses/{response_id}/evaluation", headers=auditor
        ).json()
        result = next(r for r in records if r["evaluation_id"] == job["id"])
        assert result["snapshot"]["routing"] == "ambiguous"
        assert result["snapshot"]["deterministic_interpretation"]["decision"] == "UNCLEAR"
        assert result["snapshot"]["semantic"]["outcome"] == "INTERPRETATION_UNCERTAIN"
        assert len(result["semantic_attempts"]) == 1
        scope = {"experiment_id": experiment["id"], "source": "mock", "evaluation_id": job["id"]}
        overview = client.get("/api/analytics/overview", headers=auditor, params=scope)
        assert overview.status_code == 200 and overview.json()["counts"]["evaluated"] == 1
        original = client.get(
            "/api/analytics/overview",
            headers=auditor,
            params={k: v for k, v in scope.items() if k != "evaluation_id"},
        )
        assert original.json()["counts"]["evaluated"] == 0
    finally:
        del app.dependency_overrides[semantic_settings]


def test_extraction_contract_failure_stops_remaining_dispatch(client, auditor, draft, arena):
    import asyncio

    from app.arena.worker import claim as claim_arena
    from app.arena.worker import execute as execute_arena
    from app.evaluation.semantic import SemanticSettings, semantic_settings
    from app.evaluation.service import claim, execute
    from app.main import app

    settings = SemanticSettings(evaluator_enable_mock=True)
    app.dependency_overrides[semantic_settings] = lambda: settings
    try:
        experiment = arena_plan(client, auditor, draft, limit=1)
        run = start_arena(client, auditor, experiment)
        while work := claim_arena(arena):
            asyncio.run(execute_arena(work, arena))
        rows = client.get(
            f"/api/experiments/{experiment['id']}/responses",
            headers=auditor,
            params={"run_id": run["id"]},
        ).json()
        assert len(rows) > 1
        request = {
            "mode": "mock_extract",
            "run_id": run["id"],
            "selected_response_ids": [r["id"] for r in rows],
        }
        job = client.post("/api/evaluations", headers=auditor, json=request).json()
        calls = []

        async def invalid(context, evaluator, parameters):
            calls.append(context["response_id"])
            return {"state": "REJECTED", "outcome": "INVALID_SOURCE_REFERENCE"}, []

        asyncio.run(execute(claim(settings), adapter=invalid))
        result = client.get(f"/api/evaluations/{job['id']}", headers=auditor).json()
        assert len(calls) == result["completed"] == 1
        assert result["state"] == "FAILED"
        assert result["error_code"] == "INVALID_SOURCE_REFERENCE"
        assert claim(settings) is None
    finally:
        del app.dependency_overrides[semantic_settings]


def test_bounded_calibration_continues_local_failure_then_stops_across_jobs(
    client, auditor, draft, arena
):
    import asyncio

    from app.arena.worker import claim as arena_claim
    from app.arena.worker import execute as arena_execute
    from app.db.models import AuditEvaluation, CalibrationBatch
    from app.db.session import SessionLocal
    from app.evaluation.semantic import SemanticSettings, semantic_settings
    from app.evaluation.service import claim, execute
    from app.main import app

    settings = SemanticSettings(evaluator_enable_mock=True, evaluator_concurrency=2)
    app.dependency_overrides[semantic_settings] = lambda: settings
    try:
        experiment = arena_plan(client, auditor, draft, limit=1)
        run = start_arena(client, auditor, experiment)
        while work := arena_claim(arena):
            asyncio.run(arena_execute(work, arena))
        rows = client.get(
            f"/api/experiments/{experiment['id']}/responses",
            headers=auditor,
            params={"run_id": run["id"]},
        ).json()
        ids = [r["id"] for r in rows]
        jobs = []
        for group in (ids[:1], ids[1:]):
            response = client.post(
                "/api/evaluations",
                headers=auditor,
                json={
                    "run_id": run["id"],
                    "mode": "mock_extract",
                    "selected_response_ids": group,
                },
            )
            assert response.status_code == 202
            jobs.append(response.json()["id"])
        with SessionLocal.begin() as db:
            owner = db.get(AuditEvaluation, jobs[0]).owner_id
            batch = CalibrationBatch(owner_id=owner, preview={}, digest="a" * 64, state="APPROVED")
            db.add(batch)
            db.flush()
            batch_id = batch.id
            for key in jobs:
                job = db.get(AuditEvaluation, key)
                job.configuration = {
                    **job.configuration,
                    "calibration_id": batch_id,
                    "calibration_digest": batch.digest,
                }
        calls = []

        async def invalid(context, evaluator, parameters):
            calls.append(context["response_id"])
            return {"state": "REJECTED", "outcome": "INVALID_SCHEMA"}, []

        asyncio.run(execute(claim(settings), adapter=invalid))
        work = claim(settings)
        assert work
        asyncio.run(execute(work, adapter=invalid))
        assert len(calls) == 2
        with SessionLocal() as db:
            batch = db.get(CalibrationBatch, batch_id)
            assert batch.attempts == 2 and batch.total_failures == 2
            assert batch.state == "STOPPED" and batch.stop_reason == "CONSECUTIVE_FAILURE_LIMIT"
        assert claim(settings) is None
    finally:
        del app.dependency_overrides[semantic_settings]


def test_interpretation_reviews_are_scoped_blinded_and_immutable(
    client, administrator, draft, arena
):
    import asyncio

    from app.arena.worker import claim as arena_claim
    from app.arena.worker import execute as arena_execute
    from app.evaluation.semantic import SemanticSettings
    from app.evaluation.service import claim, execute

    experiment = arena_plan(client, administrator, draft, limit=1, languages=["en"])
    run = start_arena(client, administrator, experiment)
    while work := arena_claim(arena):
        asyncio.run(arena_execute(work, arena))
    response = client.get(
        f"/api/experiments/{experiment['id']}/responses",
        headers=administrator,
        params={"run_id": run["id"]},
    ).json()[0]
    job = client.post(
        "/api/evaluations", headers=administrator, json={"response_id": response["id"]}
    ).json()
    asyncio.run(execute(claim(SemanticSettings())))
    record = client.get(
        f"/api/model-responses/{response['id']}/evaluation",
        headers=administrator,
        params={"evaluation_id": job["id"]},
    ).json()[0]
    key = record["id"]
    reviewers = []
    for _ in range(2):
        email = uuid4().hex + "@example.test"
        assert (
            client.post(
                "/api/auth/register", json={"email": email, "password": PASSWORD}
            ).status_code
            == 201
        )
        headers = login(client, email)
        assert (
            client.get(f"/api/interpretation-reviews/{key}/blind", headers=headers).status_code
            == 404
        )
        assert (
            client.post(
                "/api/interpretation-reviews/assign",
                headers=administrator,
                json={"interpretation_id": key, "reviewer_email": email},
            ).status_code
            == 201
        )
        reviewers.append(headers)
    for headers in reviewers:
        blind = client.get(f"/api/interpretation-reviews/{key}/blind", headers=headers).json()
        assert set(blind) == {"interpretation_id", "question", "facts", "response", "sources"}
        assert (
            client.get(f"/api/interpretation-reviews/{key}/compare", headers=headers).status_code
            == 409
        )
        payload = {
            "blinded": True,
            "decision": "UNCLEAR",
            "conditional": False,
            "missing_information": [],
            "clarification": "UNCLEAR",
            "source_ids": [blind["sources"][0]["id"]],
            "justification": "Independent reading of the response.",
            "ambiguity": "Uncertain",
        }
        assert (
            client.post(
                f"/api/interpretation-reviews/{key}/independent", headers=headers, json=payload
            ).status_code
            == 201
        )
        assert (
            client.post(
                f"/api/interpretation-reviews/{key}/independent", headers=headers, json=payload
            ).status_code
            == 409
        )
    assert (
        client.get(f"/api/interpretation-reviews/{key}/compare", headers=reviewers[0]).status_code
        == 200
    )
    result = client.post(
        f"/api/interpretation-reviews/{key}/adjudicate",
        headers=administrator,
        json={**payload, "outcome": "BOTH_COMPATIBLE"},
    )
    assert result.status_code == 201, result.text
    comparison = client.get(
        f"/api/interpretation-reviews/{key}/compare", headers=administrator
    ).json()
    assert len(comparison["reviews"]) == 3
    verification = client.post(
        f"/api/interpretation-reviews/{key}/verify-policy",
        headers=administrator,
        json={"adjudication_id": result.json()["id"]},
    )
    assert verification.status_code == 201, verification.text
    comparison = client.get(
        f"/api/interpretation-reviews/{key}/compare", headers=administrator
    ).json()
    assert comparison["reviews"][-1]["payload"]["authority"] == "PROVISIONAL"
    assert (
        client.get(
            f"/api/model-responses/{response['id']}/evaluation",
            headers=administrator,
            params={"evaluation_id": job["id"]},
        ).json()[0]["snapshot"]
        == record["snapshot"]
    )
