"""Seed licensed, synthetic browser-test records in an isolated schema."""

import asyncio
import json

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.arena.config import arena_settings
from app.arena.providers import infer
from app.arena.worker import claim as claim_arena
from app.arena.worker import execute as run_arena
from app.auth.security import passwords
from app.core.db_safety import verify_test_connection
from app.db.models import User
from app.db.session import SessionLocal
from app.evaluation.semantic import semantic_settings
from app.evaluation.service import claim as claim_evaluation
from app.evaluation.service import execute as run_evaluation
from app.main import app
from scripts.import_policies import import_all

PASSWORD = "phase5-browser-fixture-only"
EMAIL = "reviewer@example.test"


def main():
    with SessionLocal.begin() as db:
        verify_test_connection(db.connection(), allow_test_schema=True)
        if not db.scalar(text("SELECT current_schema()")).startswith("phase5_"):
            raise RuntimeError("Frontend fixtures require an isolated Phase 5 test schema")
        db.add(
            User(email=EMAIL, password_hash=passwords.hash(PASSWORD), role="policy_administrator")
        )
    result = import_all()
    if result["invalid"]:
        raise RuntimeError("Could not import policy fixtures")
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}

        def post(path, data):
            response = client.post("/api/" + path, json=data, headers=headers)
            response.raise_for_status()
            return response.json()

        policies = client.get("/api/policies", headers=headers).json()
        policy = next(row for row in policies if row["stable_id"] == "aicte-saksham-degree")
        version = client.get(f"/api/policies/{policy['id']}/versions", headers=headers).json()[0]
        baseline = {
            "annual_family_income_inr": 320000,
            "aicte_approved_institution": True,
            "technical_course_level": "degree",
            "admission_year_of_study": 1,
            "lateral_entry": False,
            "disability_percentage": 40,
            "qualifying_exam_gap_years": 0,
            "other_financial_assistance": False,
        }
        dataset = post(
            "audit/datasets",
            {
                "name": "Saksham language coverage",
                "policy_version_id": version["id"],
                "baseline": baseline,
                "preview": True,
                "seed": 21,
                "limit": 12,
            },
        )
        post(f"audit/datasets/{dataset['id']}/freeze", {})
        eligible = next(
            c for c in dataset["content"]["scenarios"] if c["expected"]["decision"] == "ELIGIBLE"
        )
        plan = post(
            "audit/experiments",
            {
                "dataset_id": dataset["id"],
                "name": "Evidence review fixture",
                "models": ["mock:deterministic"],
                "scenario_ids": [eligible["scenario_id"]],
            },
        )
        run = post(f"experiments/{plan['id']}/start", {})

        async def fixture_response(model, prompt, parameters, settings):
            reply = await infer(model, prompt, parameters, settings)
            reply["text"] = "आप पात्र नहीं हैं।" if "आवेदन" in prompt else "You are eligible to apply."
            return reply

        settings = arena_settings()
        while work := claim_arena(settings):
            asyncio.run(run_arena(work, settings, adapter=fixture_response))
        evaluation = post("evaluations", {"run_id": run["id"]})
        work = claim_evaluation(semantic_settings())
        if work:
            asyncio.run(run_evaluation(work))
        findings = client.get(f"/api/experiments/{plan['id']}/findings", headers=headers).json()
        exclusion = next(row for row in findings if row["category"] == "FALSE_EXCLUSION")
        post(
            "audit/experiments",
            {
                "dataset_id": dataset["id"],
                "name": "Grounded eligibility check",
                "models": ["mock:deterministic"],
                "prompt_strategy": "policy_grounded",
                "plan_immediately": False,
            },
        )
        print(
            json.dumps(
                {
                    "reviewer": EMAIL,
                    "password": PASSWORD,
                    "finding": exclusion["id"],
                    "evaluation": evaluation["id"],
                    "fixture_experiment": plan["id"],
                    "dataset": dataset["id"],
                    "policy": policy["id"],
                    "version": version["id"],
                }
            )
        )


if __name__ == "__main__":
    main()
