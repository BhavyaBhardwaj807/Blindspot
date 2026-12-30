"""Preview and approve a bounded calibration without dispatching inference."""

from fastapi import APIRouter, HTTPException
from pydantic import Field

from app.api import Payload, row_dict
from app.audits.scenarios import fingerprint
from app.db.models import CalibrationBatch
from app.evaluation import conditional_contract
from app.evaluation.api import DB, EvaluationInput, Owner, Settings, enqueue
from app.evaluation.calibration_policy import POLICY

router = APIRouter(prefix="/api/interpretation-calibrations", tags=["Interpretation calibration"])


class Group(Payload):
    run_id: str
    response_ids: list[str] = Field(min_length=1, max_length=8)


class PreviewInput(Payload):
    groups: list[Group] = Field(min_length=1, max_length=8)


class Approval(Payload):
    digest: str
    confirm: bool = False


@router.post("/preview", status_code=201)
def preview(data: PreviewInput, db: DB, user: Owner, settings: Settings):
    ids = [key for group in data.groups for key in group.response_ids]
    if (
        len(ids) > 8
        or len(set(ids)) != len(ids)
        or len({g.run_id for g in data.groups}) != len(data.groups)
    ):
        raise HTTPException(422, "Select at most eight distinct responses in distinct run groups")
    groups, estimates = [], []
    for group in data.groups:
        estimate = enqueue(
            EvaluationInput(
                run_id=group.run_id,
                selected_response_ids=group.response_ids,
                mode="hybrid_extract",
                preview_only=True,
                extraction_contract="v4",
            ),
            db,
            user,
            settings,
        )
        if (
            estimate["interpreter"] != "anthropic/claude-haiku-4.5"
            or estimate["max_output_tokens"] != 1200
            or estimate["timeout_seconds"] != 45
        ):
            raise HTTPException(
                422, "Configured interpreter or limits differ from calibration policy"
            )
        groups.append(group.model_dump())
        estimates.append(estimate)
    rates = estimates[0]["published_rates_inr_per_million"]
    plan = {
        "groups": groups,
        "interpreter": "anthropic/claude-haiku-4.5",
        "prompt_version": conditional_contract.PROMPT_VERSION,
        "schema_version": conditional_contract.VERSION,
        "segmentation_version": "source-lines-v1",
        "policy": POLICY,
        "estimated_input_tokens": sum(e["estimated_input_tokens"] for e in estimates),
        "estimated_cost_inr": (
            sum(e["estimated_cost_inr"] for e in estimates)
            if all(e["estimated_cost_inr"] is not None for e in estimates)
            else None
        ),
        "published_rates_inr_per_million": rates,
        "pricing_source": "AI Credits model catalogue at preview time",
        "billing_uncertainty": "Token estimates and catalogue rates are not a spending cap.",
    }
    row = CalibrationBatch(
        owner_id=user.id, preview=plan, digest=fingerprint(plan), state="PREVIEW"
    )
    db.add(row)
    db.commit()
    return row_dict(row)


@router.post("/{batch_id}/approve")
def approve(batch_id: str, data: Approval, db: DB, user: Owner):
    from sqlalchemy import select

    row = db.scalar(
        select(CalibrationBatch)
        .where(CalibrationBatch.id == batch_id, CalibrationBatch.owner_id == user.id)
        .with_for_update()
    )
    if not row:
        raise HTTPException(404, "Calibration not found")
    if not data.confirm or data.digest != row.digest or row.state != "PREVIEW":
        raise HTTPException(409, "Explicit approval of the unchanged preview is required")
    row.state = "APPROVED"
    db.commit()
    return {"id": row.id, "state": row.state, "digest": row.digest}
