import asyncio
from copy import deepcopy
from datetime import timedelta

from sqlalchemy import select
from test_postgres_api import administrator as administrator
from test_postgres_api import arena as arena
from test_postgres_api import arena_plan, start_arena
from test_postgres_api import auditor as auditor
from test_postgres_api import client as client
from test_postgres_api import draft as draft

from app.arena.worker import claim, execute
from app.db.models import ExperimentRun, RunUnit, now
from app.db.session import SessionLocal


def test_linked_pilot_scope_counts_original_success_once(client, auditor, draft, arena):
    experiment = arena_plan(client, auditor, draft)
    original = start_arena(client, auditor, experiment)
    work = claim(arena)
    assert work
    asyncio.run(execute(work, arena))
    response = client.post(
        f"/api/experiments/{experiment['id']}/cancel",
        headers=auditor,
        params={"run_id": original["id"]},
    )
    assert response.status_code == 200
    with SessionLocal.begin() as db:
        parent = db.get(ExperimentRun, original["id"])
        units = list(db.scalars(select(RunUnit).where(RunUnit.run_id == parent.id)))
        child = ExperimentRun(
            experiment_id=parent.experiment_id,
            owner_id=parent.owner_id,
            start_key="linked-test",
            state="COMPLETED",
            deadline=now() + timedelta(minutes=1),
            configuration={**deepcopy(parent.configuration), "pilot_original_run_id": parent.id},
        )
        db.add(child)
        db.flush()
        for unit in units:
            if unit.state == "CANCELLED":
                db.add(
                    RunUnit(
                        run_id=child.id,
                        unit_id=unit.unit_id,
                        provider=unit.provider,
                        state="CANCELLED",
                        attempts=0,
                        available_at=now(),
                    )
                )
        child_id = child.id
    scope = {"run_id": child_id, "experiment_id": experiment["id"], "source": "mock"}
    data = client.get("/api/analytics/overview", headers=auditor, params=scope)
    assert data.status_code == 200
    assert data.json()["counts"]["planned"] == 6
    assert data.json()["counts"]["successful"] == 1
    responses = client.get(
        f"/api/experiments/{experiment['id']}/responses",
        headers=auditor,
        params={"run_id": child_id},
    )
    assert responses.status_code == 200 and len(responses.json()) == 1
