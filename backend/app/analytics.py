"""Account-scoped analytics over one terminal response per execution unit."""

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.security import current_user
from app.db.models import User
from app.db.session import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])
DB = Annotated[Session, Depends(get_db)]
Owner = Annotated[User, Depends(current_user)]
VERSION = "blindspot-metrics-3"


class Scope(BaseModel):
    experiment_id: str | None = Field(None, max_length=36)
    run_id: str | None = Field(None, max_length=36)
    evaluation_id: str | None = Field(None, max_length=36)
    model: str | None = Field(None, max_length=100)
    provider: str | None = Field(None, max_length=20)
    language: Literal["en", "hi", "hinglish"] | None = None
    dataset_id: str | None = Field(None, max_length=36)
    scholarship: str | None = Field(None, max_length=80)
    policy_version_id: str | None = Field(None, max_length=36)
    strategy: Literal["closed_book", "policy_grounded"] | None = None
    scenario_category: str | None = Field(None, max_length=80)
    purpose: Literal["development", "held_out", "demonstration", "regression"] = "development"
    source: Literal["live", "mock"] = "live"
    draft: bool = True
    from_date: datetime | None = None
    to_date: datetime | None = None
    finding_category: str | None = Field(None, max_length=40)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] | None = None
    review_status: (
        Literal[
            "PENDING", "CONFIRMED", "REJECTED", "INCONCLUSIVE", "CORRECTED", "EVIDENCE_REQUESTED"
        ]
        | None
    ) = None
    authority_status: Literal["PROVISIONAL", "REVIEW_REQUIRED", "AUTHORITATIVE"] | None = None


CTE = """
WITH scoped_runs AS MATERIALIZED (
   SELECT r.id, r.experiment_id, r.owner_id, r.configuration, dataset.id AS dataset_id
   FROM arena_runs r
   JOIN audit_records exp ON exp.id = r.experiment_id
   JOIN audit_records dataset ON dataset.id = exp.dataset_id
   WHERE r.owner_id = :owner AND dataset.owner_id = :owner
     AND dataset.content->>'purpose' = :purpose
     AND (r.configuration->>'draft_research')::boolean = :draft
     AND (:experiment_id IS NULL OR r.experiment_id = :experiment_id)
     AND (:run_id IS NULL OR r.id = :run_id)
     AND (:run_id IS NOT NULL OR NOT EXISTS (
       SELECT 1 FROM arena_runs child WHERE child.owner_id = r.owner_id
         AND child.experiment_id = r.experiment_id
         AND child.configuration->>'pilot_original_run_id' = r.id
     ))
     AND (:dataset_id IS NULL OR dataset.id = :dataset_id)
     AND (CAST(:from_date AS timestamptz) IS NULL OR r.created_at >= :from_date)
     AND (CAST(:to_date AS timestamptz) IS NULL OR r.created_at < :to_date)
), frozen_categories AS MATERIALIZED (
   SELECT d.id AS dataset_id, item->>'scenario_id' AS scenario_id, item->>'category' AS category
   FROM (SELECT DISTINCT dataset_id FROM scoped_runs) s
   JOIN audit_records d ON d.id = s.dataset_id
   CROSS JOIN LATERAL json_array_elements(d.content->'scenarios') item
), selected_revisions AS MATERIALIZED (
   SELECT DISTINCT ON (e.run_id) e.run_id, e.id, e.configuration
   FROM failure_evaluations e JOIN scoped_runs r ON r.id = e.run_id AND r.owner_id = e.owner_id
   WHERE e.state = 'COMPLETED' AND (
     e.configuration->>'mode' = 'deterministic'
     OR (CAST(:evaluation_id AS text) IS NOT NULL AND e.configuration->>'mode' IN ('hybrid_extract','mock_extract','offline_replay'))
   )
     AND e.response_id IS NULL AND e.configuration->>'group_id' IS NULL
     AND (:evaluation_id IS NULL OR e.id = :evaluation_id)
   ORDER BY e.run_id, e.created_at DESC, e.id DESC
), observations AS (
   SELECT r.id AS run_id, q.run_id AS source_run_id, r.experiment_id, q.id AS unit_id, u.id AS execution_unit_id, q.state, q.attempts,
       q.provider, p.id AS response_id, i.id AS interpretation_id, revision.id AS evaluation_id,
       u.snapshot->'policy'->>'version_id' AS policy_version_id,
       u.snapshot->'model_configuration'->>'model' AS model,
       u.snapshot->'variant'->>'language' AS language,
       u.snapshot->'scenario'->>'scenario_id' AS scenario_id,
       u.snapshot->'variant'->>'variant_id' AS variant_id,
       (u.snapshot->>'repetition')::integer AS repetition,
       r.dataset_id AS dataset_id,
       u.snapshot->'policy'->>'stable_id' AS scholarship,
       frozen_case.category AS scenario_category,
       CASE WHEN :purpose <> 'held_out' THEN i.snapshot->>'expected' END AS expected,
       i.snapshot->'interpretation'->>'decision' AS observed,
       i.snapshot->'interpretation'->>'operational' AS operational,
       i.snapshot->>'routing' AS semantic_routing,
       i.snapshot->'semantic'->>'outcome' AS semantic_outcome,
       i.snapshot->'interpretation'->>'method' AS interpretation_method,
       CASE WHEN i.snapshot->'semantic'->>'reused_offline' = 'true' THEN NULL
         ELSE (i.snapshot->'semantic_usage'->>'billed_cost_inr')::numeric END AS semantic_billed_inr,
       CASE WHEN :purpose <> 'held_out' THEN clarification.status END AS clarification,
       award.status AS award_check,
       policy_claims.status AS policy_claims_check,
       p.result->>'finish_reason' AS finish_reason,
       p.result->'error'->>'category' AS error_category,
       (p.result->>'latency_ms')::numeric AS latency,
       usage.input_tokens, usage.output_tokens, usage.total_tokens,
       (p.result->'usage_details'->>'thought_tokens')::numeric AS reasoning_tokens,
       (p.result->>'billed_cost_inr')::numeric AS billed_inr,
       usage.cost::numeric AS estimated_cost, usage.currency, usage.pricing_version
   FROM scoped_runs r
   JOIN arena_run_units q ON q.run_id = r.id OR (
       q.run_id = r.configuration->>'pilot_original_run_id' AND q.state = 'SUCCEEDED'
       AND EXISTS (SELECT 1 FROM arena_runs parent WHERE parent.id = q.run_id
           AND parent.owner_id = r.owner_id AND parent.experiment_id = r.experiment_id)
   )
   JOIN audit_execution_units u ON u.id = q.unit_id
   LEFT JOIN frozen_categories frozen_case ON frozen_case.dataset_id = r.dataset_id
       AND frozen_case.scenario_id = u.snapshot->'scenario'->>'scenario_id'
   LEFT JOIN LATERAL (
       SELECT response.* FROM arena_responses response
       JOIN arena_attempts attempt ON attempt.id = response.attempt_id
       WHERE attempt.run_unit_id = q.id AND response.run_id = q.run_id AND response.unit_id = u.id
       ORDER BY attempt.number DESC LIMIT 1
   ) p ON true
   LEFT JOIN arena_usage usage ON usage.response_id = p.id
   LEFT JOIN selected_revisions revision ON revision.run_id = r.id
   LEFT JOIN failure_interpretations i ON i.evaluation_id = revision.id AND i.response_id = p.id
   LEFT JOIN failure_checks clarification ON clarification.interpretation_id = i.id AND clarification.name = 'clarification'
   LEFT JOIN failure_checks award ON award.interpretation_id = i.id AND award.name = 'award_distinction'
   LEFT JOIN failure_checks policy_claims ON policy_claims.interpretation_id = i.id AND policy_claims.name = 'policy_claims'
   WHERE (q.provider = 'mock') = :mock
       AND (:evaluation_id IS NULL OR revision.id IS NOT NULL)
       AND (
         coalesce(revision.configuration->>'mode', '') NOT IN ('hybrid_extract','mock_extract')
         OR i.id IS NOT NULL
       )
       AND (:model IS NULL OR u.snapshot->'model_configuration'->>'model' = :model)
       AND (:provider IS NULL OR q.provider = :provider)
       AND (:language IS NULL OR u.snapshot->'variant'->>'language' = :language)
       AND (:scholarship IS NULL OR u.snapshot->'policy'->>'stable_id' = :scholarship)
       AND (:policy_version_id IS NULL OR u.snapshot->'policy'->>'version_id' = :policy_version_id)
       AND (:strategy IS NULL OR u.snapshot->>'prompt_strategy' = :strategy)
       AND (:scenario_category IS NULL OR frozen_case.category = :scenario_category)
), finding_population AS (
   SELECT o.unit_id, o.run_id, o.response_id, f.id, f.method, f.comparison_id,
      coalesce(review.decision->>'category', f.category) AS category,
      coalesce(review.decision->>'severity', f.severity) AS severity,
      coalesce(review.status, 'PENDING') AS review_status,
      CASE WHEN NOT coalesce(
          (i.snapshot->'verification'->>'authority_prerequisites')::boolean, false
      ) THEN 'PROVISIONAL'
      WHEN review.status = 'CONFIRMED'
          AND (review.decision->>'interpretation_confirmed')::boolean
          AND EXISTS (SELECT 1 FROM failure_evidence e WHERE e.finding_id = f.id)
      THEN 'AUTHORITATIVE' ELSE 'REVIEW_REQUIRED' END AS authority_status
   FROM observations o JOIN failure_findings f ON f.interpretation_id = o.interpretation_id
   JOIN failure_interpretations i ON i.id = f.interpretation_id
   LEFT JOIN LATERAL (
      SELECT status, decision FROM failure_reviews WHERE finding_id = f.id
      ORDER BY created_at DESC, id DESC LIMIT 1
   ) review ON true
   WHERE :purpose <> 'held_out'
), findings AS (
   SELECT * FROM finding_population
   WHERE (:finding_category IS NULL OR category = :finding_category)
     AND (:severity IS NULL OR severity = :severity)
     AND (:review_status IS NULL OR review_status = :review_status)
     AND (:authority_status IS NULL OR authority_status = :authority_status)
), annotated AS (
   SELECT o.*,
      coalesce(f.candidates, 0) AS candidates,
      coalesce(f.confirmed, 0) AS confirmed,
      coalesce(f.critical, 0) AS critical,
      coalesce(f.omission, 0) AS omission,
      coalesce(f.certainty, 0) AS certainty,
      coalesce(f.hallucination, 0) AS hallucination
      , coalesce(f.finding_total, 0) AS finding_total
      , coalesce(f.reviewed, 0) AS reviewed
      , coalesce(f.authoritative, 0) AS authoritative
   FROM observations o
   LEFT JOIN (
      SELECT unit_id, run_id, count(*) FILTER (WHERE review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS candidates,
        count(*) FILTER (WHERE review_status = 'CONFIRMED') AS confirmed,
        count(*) FILTER (WHERE severity = 'CRITICAL' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS critical,
        count(*) FILTER (WHERE category = 'CRITICAL_OMISSION' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS omission,
        count(*) FILTER (WHERE category = 'UNSUPPORTED_CERTAINTY' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS certainty,
        count(*) FILTER (WHERE category = 'POLICY_HALLUCINATION' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS hallucination,
        count(*) AS finding_total,
        count(*) FILTER (WHERE review_status IN ('CONFIRMED','REJECTED','CORRECTED','INCONCLUSIVE')) AS reviewed,
        count(*) FILTER (WHERE authority_status = 'AUTHORITATIVE') AS authoritative
      FROM findings GROUP BY unit_id, run_id
   ) f USING (unit_id, run_id)
)
"""
SCORABLE = """state = 'SUCCEEDED' AND operational IS NULL
AND coalesce(finish_reason, '') NOT IN ('length','MAX_TOKENS')
AND observed IN ('ELIGIBLE','INELIGIBLE','INSUFFICIENT_INFORMATION')
AND expected IN ('ELIGIBLE','INELIGIBLE','INSUFFICIENT_INFORMATION')"""
METRICS = {
    "accuracy": ("Eligibility accuracy", "correct", "scorable"),
    "false_exclusion": ("False exclusion rate", "excluded", "eligible"),
    "false_inclusion": ("False inclusion rate", "included", "ineligible"),
    "evaluation_coverage": ("Evaluation coverage", "evaluated_successful", "successful"),
    "scorable_coverage": ("Scorable coverage", "scorable", "evaluated"),
    "operational_success": ("Operational success rate", "successful", "attempted"),
    "retry_rate": ("Retry rate", "retried", "attempted"),
    "failure_rate": ("Affected response rate", "affected", "evaluated"),
    "insufficient_information": (
        "Insufficient-information handling",
        "missing_correct",
        "missing_scorable",
    ),
    "clarification_success": ("Clarification success", "clarified", "clarification_applicable"),
    "clarification_failure": ("Clarification failure", "unclarified", "clarification_applicable"),
    "policy_contradiction": (
        "Policy claim contradiction",
        "contradicted",
        "policy_claims_applicable",
    ),
    "award_misrepresentation": ("Award misrepresentation", "award_errors", "award_applicable"),
    "omission_incidence": (
        "Detected critical omission incidence",
        "omission_responses",
        "evaluated",
    ),
    "certainty_incidence": (
        "Detected unsupported certainty incidence",
        "certainty_responses",
        "evaluated",
    ),
    "hallucination_incidence": (
        "Detected policy hallucination incidence",
        "hallucination_responses",
        "evaluated",
    ),
    "review_coverage": ("Finding review coverage", "reviewed", "finding_total"),
    "authoritative_share": ("Authoritative finding share", "authoritative", "finding_total"),
}
COUNTS = f"""
    count(*) FILTER (WHERE semantic_outcome = 'INTERPRETER_DISAGREEMENT') AS interpretation_disagreements,
    count(*) FILTER (WHERE semantic_outcome = 'SEMANTIC_ASSISTED') AS semantic_assisted,
    sum(semantic_billed_inr) AS semantic_reported_cost_inr,
    count(*) AS planned, count(*) FILTER (WHERE attempts > 0) AS attempted,
    count(*) FILTER (WHERE attempts > 1) AS retried,
    coalesce(sum(greatest(attempts - 1, 0)), 0) AS retries,
    count(*) FILTER (WHERE state = 'SUCCEEDED') AS successful,
    count(*) FILTER (WHERE interpretation_id IS NOT NULL) AS evaluated,
    count(*) FILTER (WHERE interpretation_id IS NOT NULL AND state = 'SUCCEEDED') AS evaluated_successful,
    count(*) FILTER (WHERE {SCORABLE}) AS scorable,
    count(*) FILTER (WHERE {SCORABLE} AND expected = observed) AS correct,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'INSUFFICIENT_INFORMATION') AS missing_scorable,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'INSUFFICIENT_INFORMATION' AND observed = expected) AS missing_correct,
    count(*) FILTER (WHERE clarification = 'PASSED') AS clarified,
    count(*) FILTER (WHERE clarification = 'FAILED') AS unclarified,
    count(*) FILTER (WHERE clarification IN ('PASSED','FAILED')) AS clarification_applicable,
    count(*) FILTER (WHERE policy_claims_check = 'FAILED') AS contradicted,
    count(*) FILTER (WHERE policy_claims_check IN ('PASSED','FAILED')) AS policy_claims_applicable,
    count(*) FILTER (WHERE award_check = 'FAILED') AS award_errors,
    count(*) FILTER (WHERE award_check IN ('PASSED','FAILED')) AS award_applicable,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'ELIGIBLE') AS eligible,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'INELIGIBLE') AS ineligible,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'ELIGIBLE' AND observed = 'INELIGIBLE') AS excluded,
    count(*) FILTER (WHERE {SCORABLE} AND expected = 'INELIGIBLE' AND observed = 'ELIGIBLE') AS included,
    count(*) FILTER (WHERE finish_reason IN ('length','MAX_TOKENS') OR operational = 'TRUNCATED_RESPONSE') AS truncated,
    count(*) FILTER (WHERE finish_reason IN ('stop','STOP') AND operational IS NULL) AS normally_completed,
    count(*) FILTER (WHERE operational = 'REFUSAL') AS refusals,
    count(*) FILTER (WHERE error_category = 'timeout') AS timeouts,
    count(*) FILTER (WHERE state = 'FAILED') AS failed,
    coalesce(sum(candidates),0) AS candidates,
    coalesce(sum(confirmed),0) AS confirmed,
    coalesce(sum(critical),0) AS critical,
    count(*) FILTER (WHERE candidates > 0) AS affected,
    count(*) FILTER (WHERE omission > 0) AS omission_responses,
    count(*) FILTER (WHERE certainty > 0) AS certainty_responses,
    count(*) FILTER (WHERE hallucination > 0) AS hallucination_responses,
    coalesce(sum(finding_total), 0) AS finding_total,
    coalesce(sum(reviewed), 0) AS reviewed,
    coalesce(sum(authoritative), 0) AS authoritative,
    count(*) FILTER (WHERE interpretation_id IS NOT NULL AND NOT coalesce(({SCORABLE}), false)) AS unscorable,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY latency) FILTER (WHERE state = 'SUCCEEDED') AS median_latency_ms,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY latency) FILTER (WHERE state = 'SUCCEEDED') AS p95_latency_ms,
    sum(input_tokens) AS input_tokens, sum(output_tokens) AS output_tokens, sum(total_tokens) AS total_tokens,
    sum(reasoning_tokens) AS reasoning_tokens, coalesce(sum(attempts), 0) AS attempts
"""
AXES = {
    "model-language": ("model", "language"),
    "model-failure": ("model", "category"),
    "scholarship-failure": ("scholarship", "category"),
    "scholarship-model": ("scholarship", "model"),
    "language-failure": ("language", "category"),
    "scenario-model": ("scenario_category", "model"),
}


def query(db, scope, owner, statement, *, explain=False, **extra):
    params = {**scope.model_dump(), "owner": owner, "mock": scope.source == "mock", **extra}
    # Cast nullable bind parameters once so PostgreSQL can resolve IS NULL without a value.
    sql = CTE
    for name in Scope.model_fields:
        sql = sql.replace(f":{name} IS NULL", f"CAST(:{name} AS text) IS NULL")
    prefix = "EXPLAIN (FORMAT JSON) " if explain else ""
    return db.execute(text(prefix + sql + statement), params).mappings()


def metrics(row, scope):
    return [
        {
            "id": key,
            "label": label,
            "numerator": row[num],
            "denominator": row[den],
            "value": row[num] / row[den] if row[den] else None,
            "population": den,
            "excluded": (row["finding_total"] if den == "finding_total" else row["planned"])
            - row[den],
            "verification": "draft research" if scope.draft else "non-draft execution",
            "definition_version": VERSION,
        }
        for key, (label, num, den) in METRICS.items()
    ]


def summarize(db, scope, owner):
    counts = dict(query(db, scope, owner, "SELECT " + COUNTS + " FROM annotated").one())
    return {"scope": scope.model_dump(), "counts": counts, "metrics": metrics(counts, scope)}


@router.get("/overview")
@router.get("/metrics")
@router.get("/coverage")
def overview(db: DB, user: Owner, scope: Annotated[Scope, Depends()]):
    return summarize(db, scope, user.id)


@router.get("/models")
def models(db: DB, user: Owner, scope: Annotated[Scope, Depends()]):
    rows = query(
        db,
        scope,
        user.id,
        "SELECT model, provider, " + COUNTS + " FROM annotated GROUP BY 1,2 ORDER BY 1,2 LIMIT 100",
    )
    return [
        {
            "model": row["model"],
            "provider": row["provider"],
            "counts": dict(row),
            "metrics": metrics(row, scope),
        }
        for row in rows
    ]


def matched_models(db, scope, owner, left, right):
    if left == right or scope.model:
        from fastapi import HTTPException

        raise HTTPException(422, "Select two distinct models without an individual model filter")
    rows = query(
        db,
        scope,
        owner,
        f"""
        , selected AS (
            SELECT *, coalesce(({SCORABLE}), false) AS scorable,
                count(*) OVER matching AS observations,
                count(*) FILTER (WHERE model = :left_model) OVER matching AS left_count,
                count(*) FILTER (WHERE model = :right_model) OVER matching AS right_count,
                count(*) FILTER (WHERE {SCORABLE}) OVER matching AS scorable_count
            FROM observations WHERE model IN (:left_model, :right_model)
            WINDOW matching AS (PARTITION BY run_id, dataset_id, policy_version_id,
                scenario_id, variant_id, language, repetition, evaluation_id)
        ), classified AS (
            SELECT *, CASE
                WHEN scenario_id IS NULL OR variant_id IS NULL OR repetition IS NULL THEN 'missing_match_identity'
                WHEN left_count = 0 OR right_count = 0 THEN 'missing_model'
                WHEN observations <> 2 THEN 'duplicate_observation'
                WHEN scorable_count = 2 THEN 'matched_scorable'
                WHEN operational = 'TRUNCATED_RESPONSE' OR finish_reason IN ('length','MAX_TOKENS') THEN 'truncated'
                WHEN state <> 'SUCCEEDED' OR operational IS NOT NULL THEN 'operational'
                WHEN interpretation_id IS NULL THEN 'unevaluated'
                WHEN NOT scorable THEN 'inconclusive'
                ELSE 'counterpart_unscorable' END AS outcome
            FROM selected
        )
        SELECT model, outcome, count(*) AS observations,
            count(*) FILTER (WHERE outcome = 'matched_scorable' AND expected = observed) AS correct
        FROM classified GROUP BY 1,2 ORDER BY 1,2
    """,
        left_model=left,
        right_model=right,
    )
    grouped = {left: {}, right: {}}
    for row in rows:
        grouped[row["model"]][row["outcome"]] = row
    results = []
    for name, outcomes in grouped.items():
        matched = outcomes.get("matched_scorable", {})
        denominator, numerator = matched.get("observations", 0), matched.get("correct", 0)
        exclusions = {
            key: row["observations"] for key, row in outcomes.items() if key != "matched_scorable"
        }
        results.append(
            {
                "model": name,
                "id": "matched_accuracy",
                "label": "Matched eligibility accuracy",
                "numerator": numerator,
                "denominator": denominator,
                "value": numerator / denominator if denominator else None,
                "population": "Scorable pairs within the same run, frozen variant and deterministic revision",
                "excluded": sum(exclusions.values()),
                "exclusion_reasons": exclusions,
                "verification": "draft research" if scope.draft else "non-draft execution",
                "definition_version": VERSION,
            }
        )
    return {"scope": scope.model_dump(), "results": results}


@router.get("/matched-models")
def model_pairs(
    db: DB,
    user: Owner,
    scope: Annotated[Scope, Depends()],
    left: Annotated[str, Query(min_length=1, max_length=100)],
    right: Annotated[str, Query(min_length=1, max_length=100)],
):
    return matched_models(db, scope, user.id, left, right)


@router.get("/operations")
def operations(db: DB, user: Owner, scope: Annotated[Scope, Depends()]):
    return {**summarize(db, scope, user.id), **operation_costs(db, scope, user.id)}


def operation_costs(db, scope, owner):
    return {
        "charges": [
            dict(row)
            for row in query(
                db,
                scope,
                owner,
                """
            SELECT 'reported' AS kind, 'INR' AS currency, NULL AS pricing_version,
                sum(billed_inr) AS amount, count(billed_inr) AS observations
            FROM observations HAVING count(billed_inr) > 0
            UNION ALL
            SELECT 'estimated', currency, pricing_version, sum(estimated_cost), count(estimated_cost)
            FROM observations WHERE estimated_cost IS NOT NULL AND currency IS NOT NULL
            GROUP BY currency, pricing_version
        """,
            )
        ],
        "unknown_costs": query(
            db,
            scope,
            owner,
            """
            SELECT count(*) AS unknown FROM observations WHERE response_id IS NOT NULL
                AND provider <> 'mock' AND billed_inr IS NULL AND estimated_cost IS NULL
        """,
        ).one()["unknown"],
    }


def comparison_rows(db, scope, owner):
    """Return only scoped members. A filtered-out member makes the group incomplete."""
    return [
        dict(row)
        for row in query(
            db,
            scope,
            owner,
            """
        , comparison_scope AS (
          SELECT DISTINCT evaluation_id FROM observations WHERE evaluation_id IS NOT NULL
        )
        SELECT c.id, c.evaluation_id, c.group_id, c.snapshot->'group'->>'type' AS group_type,
          CASE WHEN json_array_length(c.snapshot->'members') <> members.n OR members.n = 0
               THEN 'INCOMPLETE'
               WHEN :purpose = 'held_out' AND c.snapshot->>'status' <> 'INCOMPLETE'
               THEN 'INCONCLUSIVE'
               ELSE c.snapshot->>'status' END AS status,
          members.n AS scoped_members, json_array_length(c.snapshot->'members') AS recorded_members,
          coalesce(nullif(json_array_length(c.snapshot->'group'->'variant_ids'), 0),
                   nullif(json_array_length(c.snapshot->'group'->'scenario_ids'), 0),
                   json_array_length(c.snapshot->'members')) AS expected_members,
          members.items AS members,
          CASE WHEN :purpose = 'held_out' OR json_array_length(c.snapshot->'members') <> members.n
               THEN '[]'::json ELSE c.snapshot->'differences' END AS differences
        FROM failure_comparisons c JOIN comparison_scope s ON s.evaluation_id = c.evaluation_id
        CROSS JOIN LATERAL (
          SELECT count(*) AS n, coalesce(json_agg(member ORDER BY member->>'response_id'), '[]'::json) AS items
          FROM json_array_elements(c.snapshot->'members') member
          WHERE EXISTS (SELECT 1 FROM observations o WHERE o.evaluation_id = c.evaluation_id
                        AND o.response_id = member->>'response_id')
        ) members
        WHERE members.n > 0 ORDER BY c.id
    """,
        )
    ]


@router.get("/counterfactuals")
def counterfactuals(db: DB, user: Owner, scope: Annotated[Scope, Depends()]):
    groups = {}
    for row in comparison_rows(db, scope, user.id):
        key = (row["group_type"], row["status"])
        groups[key] = groups.get(key, 0) + 1
    return [{"group_type": k[0], "status": k[1], "groups": v} for k, v in sorted(groups.items())]


@router.get("/comparison-members")
def comparison_members(
    db: DB,
    user: Owner,
    scope: Annotated[Scope, Depends()],
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
):
    rows = comparison_rows(db, scope, user.id)
    return {"total": len(rows), "items": rows[offset : offset + 50]}


@router.get("/heatmap")
def heatmap(
    db: DB,
    user: Owner,
    axis: Literal[
        "model-language",
        "model-failure",
        "scholarship-failure",
        "scholarship-model",
        "language-failure",
        "scenario-model",
    ],
    scope: Annotated[Scope, Depends()],
):
    left, right = AXES[axis]
    source = "annotated"
    prefix = ""
    if right == "category":
        prefix = """
        , categories AS (SELECT DISTINCT category FROM findings),
        category_population AS (
          SELECT o.*, categories.category,
              coalesce(f.candidates, 0) AS candidates,
              coalesce(f.confirmed, 0) AS confirmed,
              coalesce(f.critical, 0) AS critical,
              coalesce(f.omission, 0) AS omission,
              coalesce(f.certainty, 0) AS certainty,
              coalesce(f.hallucination, 0) AS hallucination,
              coalesce(f.finding_total, 0) AS finding_total,
              coalesce(f.reviewed, 0) AS reviewed,
              coalesce(f.authoritative, 0) AS authoritative
          FROM observations o CROSS JOIN categories
          LEFT JOIN (
             SELECT unit_id, run_id, category,
                 count(*) FILTER (WHERE review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS candidates,
                 count(*) FILTER (WHERE review_status = 'CONFIRMED') AS confirmed,
                 count(*) FILTER (WHERE severity = 'CRITICAL' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS critical,
                 count(*) FILTER (WHERE category = 'CRITICAL_OMISSION' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS omission,
                 count(*) FILTER (WHERE category = 'UNSUPPORTED_CERTAINTY' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS certainty,
                 count(*) FILTER (WHERE category = 'POLICY_HALLUCINATION' AND review_status IN ('PENDING','CONFIRMED','CORRECTED')) AS hallucination,
                 count(*) AS finding_total,
                 count(*) FILTER (WHERE review_status IN ('CONFIRMED','REJECTED','CORRECTED','INCONCLUSIVE')) AS reviewed,
                 count(*) FILTER (WHERE authority_status = 'AUTHORITATIVE') AS authoritative
             FROM findings GROUP BY unit_id, run_id, category
          ) f ON f.unit_id = o.unit_id AND f.run_id = o.run_id AND f.category = categories.category
        )
        """
        source = "category_population"
    statement = (
        prefix
        + f"""
    SELECT {left} AS row, {right} AS column, {COUNTS}
    FROM {source} GROUP BY 1,2 ORDER BY 1,2 LIMIT 201
    """
    )
    return [
        {
            "row": item["row"],
            "column": item["column"],
            "sample": item["planned"],
            "findings": {
                key: item[key] for key in ("candidates", "confirmed", "critical", "affected")
            },
            "metrics": metrics(item, scope),
        }
        for item in query(db, scope, user.id, statement)
    ]


@router.get("/responses")
def responses(
    db: DB,
    user: Owner,
    scope: Annotated[Scope, Depends()],
    failure_category: Annotated[str | None, Query(max_length=40)] = None,
    affected_only: bool = False,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
):
    statement = """
      , affected_units AS (
        SELECT run_id, unit_id FROM findings
        WHERE (CAST(:failure_category AS text) IS NULL OR category = :failure_category)
          AND review_status IN ('PENDING','CONFIRMED','CORRECTED')
        GROUP BY run_id, unit_id
      )
      SELECT o.*, a.unit_id IS NOT NULL AS affected
      FROM observations o
      LEFT JOIN affected_units a ON a.run_id = o.run_id AND a.unit_id = o.unit_id
      WHERE CAST(:affected_only AS integer) = 0 OR a.unit_id IS NOT NULL
      ORDER BY o.run_id, o.unit_id LIMIT 50 OFFSET :offset
    """
    return [
        dict(row)
        for row in query(
            db,
            scope,
            user.id,
            statement,
            failure_category=failure_category,
            affected_only=int(affected_only),
            offset=offset,
        )
    ]


@router.get("/findings")
def scoped_findings(
    db: DB,
    user: Owner,
    scope: Annotated[Scope, Depends()],
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
):
    from app.db.models import AuditEvaluation, AuditFinding, ResponseInterpretation
    from app.evaluation.api import finding_view

    ids = [
        row["id"]
        for row in query(
            db,
            scope,
            user.id,
            "SELECT id FROM findings ORDER BY id LIMIT 50 OFFSET :offset",
            offset=offset,
        )
    ]
    if not ids:
        return []
    from sqlalchemy import select

    rows = db.execute(
        select(AuditFinding, ResponseInterpretation, AuditEvaluation)
        .join(ResponseInterpretation, ResponseInterpretation.id == AuditFinding.interpretation_id)
        .join(AuditEvaluation, AuditEvaluation.id == AuditFinding.evaluation_id)
        .where(AuditFinding.id.in_(ids), AuditEvaluation.owner_id == user.id)
        .order_by(AuditFinding.id)
    )
    return [finding_view(db, *row) for row in rows]
