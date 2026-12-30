"""Immutable bounded audit reports and in-memory downloads."""

import csv
import hashlib
import io
import json
from html import escape
from typing import Literal

import pymupdf
from fastapi import APIRouter, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.analytics import (
    COUNTS,
    DB,
    VERSION,
    Owner,
    Scope,
    comparison_rows,
    metrics,
    operation_costs,
    query,
    summarize,
)
from app.db.models import AuditEvaluation, AuditRecord, AuditReport

router = APIRouter(prefix="/api/reports", tags=["Audit reports"])
MAX_OBSERVATIONS = 500
LIMITATIONS = (
    "Descriptive results for a selected research population. "
    "Unscorable responses are excluded from eligibility rates. "
    "Draft findings remain provisional pending independent validation."
)
FORMATS = ["pdf", "csv", "json"]
CSVSection = Literal[
    "observations",
    "evaluation",
    "findings",
    "evidence",
    "metrics",
    "operations",
    "comparisons",
    "case_studies",
]


def metadata(report):
    return {
        "id": report.id,
        "created_at": report.created_at,
        "digest": report.digest,
        "scope": report.snapshot["scope"],
        "formats": FORMATS,
        "status": "READY",
    }


def owned(db, report_id, owner):
    report = db.scalar(
        select(AuditReport).where(AuditReport.id == report_id, AuditReport.owner_id == owner)
    )
    if report is None:
        raise HTTPException(404, "Audit report not found")
    return report


def build(db, scope, owner, *, preview_only=False):
    if not scope.experiment_id:
        raise HTTPException(422, "Select an experiment")
    experiment = db.scalar(
        select(AuditRecord).where(
            AuditRecord.id == scope.experiment_id,
            AuditRecord.owner_id == owner,
            AuditRecord.kind == "experiment",
        )
    )
    if experiment is None:
        raise HTTPException(404, "Experiment not found")
    if preview_only:
        counts = dict(
            query(
                db,
                scope,
                owner,
                "SELECT "
                + COUNTS
                + """,
            (SELECT count(*) FROM findings) AS report_findings,
            (SELECT count(*) FROM findings f JOIN failure_evidence e ON e.finding_id=f.id)
                AS report_evidence
            FROM annotated
        """,
            ).one()
        )
        finding_count = counts.pop("report_findings")
        evidence_count = counts.pop("report_evidence")
        for amount, limit, label in (
            (counts["planned"], MAX_OBSERVATIONS, "units"),
            (finding_count, MAX_OBSERVATIONS, "findings"),
            (evidence_count, 5000, "evidence references"),
        ):
            if amount > limit:
                raise HTTPException(
                    422, f"Choose a narrower report scope (maximum {limit} {label})"
                )
        dataset = db.get(AuditRecord, experiment.dataset_id)
        return jsonable_encoder(
            {
                "scope": scope.model_dump(),
                "counts": counts,
                "metrics": metrics(counts, scope),
                "schema_version": 3,
                "metric_version": VERSION,
                "experiment_name": experiment.content.get("configuration", {}).get("name"),
                "dataset": {
                    "id": dataset.id,
                    "fingerprint": dataset.content.get("fingerprint"),
                    "policy": dataset.content.get("policy"),
                },
                "operations": operation_costs(db, scope, owner),
                "research_classification": "DRAFT_RESEARCH"
                if scope.draft
                else "NON_DRAFT_EXECUTION",
                "limitations": LIMITATIONS,
            }
        )
    rows = [
        dict(row)
        for row in query(
            db,
            scope,
            owner,
            f"SELECT * FROM observations ORDER BY run_id, unit_id LIMIT {MAX_OBSERVATIONS + 1}",
        )
    ]
    if len(rows) > MAX_OBSERVATIONS:
        raise HTTPException(422, "Choose a narrower report scope (maximum 500 units)")
    dataset = db.get(AuditRecord, experiment.dataset_id)
    findings = [
        dict(row)
        for row in query(
            db,
            scope,
            owner,
            """
            SELECT f.id, f.method, f.response_id, f.comparison_id, f.review_status, f.authority_status,
                f.category AS current_category, f.severity AS current_severity,
                ARRAY(SELECT e.snapshot->>'evidence_id' FROM failure_evidence e
                      WHERE e.finding_id = f.id ORDER BY e.id) AS evidence_ids
            FROM findings f ORDER BY f.id LIMIT 501
        """,
        )
    ]
    if len(findings) > MAX_OBSERVATIONS:
        raise HTTPException(422, "Choose a narrower report scope (maximum 500 findings)")
    evidence = [
        dict(row)
        for row in query(
            db,
            scope,
            owner,
            """
            SELECT f.id AS finding_id, e.snapshot->>'evidence_id' AS evidence_id,
                e.snapshot->>'pdf_page' AS pdf_page, e.snapshot->>'section' AS section,
                e.snapshot->>'rule_id' AS rule_id, e.snapshot->>'relationship' AS relationship,
                left(e.snapshot->>'excerpt', 1200) AS excerpt
            FROM findings f JOIN failure_evidence e ON e.finding_id = f.id
            ORDER BY f.id, e.id LIMIT 5001
        """,
        )
    ]
    if len(evidence) > 5000:
        raise HTTPException(
            422, "Choose a narrower report scope (maximum 5000 evidence references)"
        )
    cases = (
        []
        if preview_only
        else [
            dict(row)
            for row in query(
                db,
                scope,
                owner,
                """
        , case_findings AS (
          SELECT response_id, array_agg(id ORDER BY id) AS ids FROM findings GROUP BY response_id
        )
        SELECT o.response_id, o.evaluation_id, o.scenario_id, o.variant_id, o.language, o.model,
          CASE WHEN :purpose <> 'held_out' THEN coalesce(i.snapshot->>'question',
              u.snapshot->'variant'->>'query') END AS question,
          CASE WHEN :purpose <> 'held_out' THEN p.result->>'text' END AS response,
          o.expected, o.observed, o.operational,
          coalesce(f.ids, ARRAY[]::varchar[]) AS finding_ids
        FROM observations o LEFT JOIN failure_interpretations i ON i.id = o.interpretation_id
        JOIN audit_execution_units u ON u.id = o.execution_unit_id
        LEFT JOIN arena_responses p ON p.id = o.response_id
        LEFT JOIN case_findings f ON f.response_id = o.response_id
        WHERE o.response_id IS NOT NULL ORDER BY o.run_id, o.unit_id
    """,
            )
        ]
    )
    comparisons = [] if preview_only else comparison_rows(db, scope, owner)
    group_findings = {}
    for finding in findings:
        if finding["comparison_id"]:
            group_findings.setdefault(finding["comparison_id"], []).append(finding["id"])
    related = {}
    for comparison in comparisons:
        for member in comparison["members"]:
            related.setdefault(member["response_id"], []).extend(
                group_findings.get(comparison["id"], [])
            )
    for case in cases:
        case["finding_ids"] = sorted(
            set(case["finding_ids"] + related.get(case["response_id"], []))
        )
    evaluation = db.get(AuditEvaluation, scope.evaluation_id) if scope.evaluation_id else None
    research_notes = (
        evaluation.configuration.get("phase73_report_context")
        if evaluation and evaluation.owner_id == owner
        else None
    )
    return jsonable_encoder(
        {
            **summarize(db, scope, owner),
            "schema_version": 3,
            "metric_version": VERSION,
            "experiment_name": experiment.content.get("configuration", {}).get("name"),
            "dataset": {
                "id": dataset.id,
                "fingerprint": dataset.content.get("fingerprint"),
                "policy": dataset.content.get("policy"),
            },
            "observations": rows,
            "findings": findings,
            "evidence": evidence,
            "comparisons": comparisons,
            "case_studies": cases,
            "research_classification": "DRAFT_RESEARCH" if scope.draft else "NON_DRAFT_EXECUTION",
            "operations": operation_costs(db, scope, owner),
            "limitations": LIMITATIONS,
            **({"research_notes": research_notes} if research_notes else {}),
        }
    )


@router.post("/preview")
def preview(scope: Scope, db: DB, user: Owner):
    snapshot = build(db, scope, user.id, preview_only=True)
    return {
        key: value
        for key, value in snapshot.items()
        if key not in {"observations", "findings", "evidence", "comparisons", "case_studies"}
    }


@router.post("", status_code=201)
def create(scope: Scope, db: DB, user: Owner):
    # Keep the population and its summary on one MVCC snapshot.
    # Authentication has already opened a read-committed transaction.
    owner = user.id
    db.rollback()
    db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
    snapshot = build(db, scope, owner)
    db.commit()
    digest = hashlib.sha256(
        json.dumps(snapshot, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    db.execute(
        insert(AuditReport)
        .values(owner_id=owner, digest=digest, snapshot=snapshot)
        .on_conflict_do_nothing(constraint="uq_audit_report_snapshot")
    )
    db.commit()
    report = db.scalar(
        select(AuditReport).where(AuditReport.owner_id == owner, AuditReport.digest == digest)
    )
    return metadata(report)


@router.get("")
def reports(db: DB, user: Owner):
    return [
        metadata(row)
        for row in db.scalars(
            select(AuditReport)
            .where(AuditReport.owner_id == user.id)
            .order_by(AuditReport.created_at.desc())
            .limit(50)
        )
    ]


@router.get("/{report_id}")
@router.get("/{report_id}/status")
def report_detail(report_id: str, db: DB, user: Owner):
    return metadata(owned(db, report_id, user.id))


def spreadsheet_cell(value):
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value
    return value


def csv_rows(snapshot, section):
    if section == "metrics":
        return snapshot.get("metrics", [])
    if section == "comparisons":
        return [
            {
                **row,
                "members": json.dumps(row.get("members", []), ensure_ascii=False),
                "differences": json.dumps(row.get("differences", []), ensure_ascii=False),
            }
            for row in snapshot.get(section, [])
        ]
    if section == "evaluation":
        fields = ("response_id", "evaluation_id", "expected", "observed", "operational")
        return [
            {field: item.get(field) for field in fields}
            for item in snapshot["observations"]
            if item.get("evaluation_id")
        ]
    if section == "operations":
        return [
            {"metric": name, "value": value, "currency": None, "pricing_version": None}
            for name, value in snapshot["counts"].items()
        ] + [
            {
                "metric": item["kind"],
                "value": item["amount"],
                "currency": item["currency"],
                "pricing_version": item["pricing_version"],
            }
            for item in snapshot.get("operations", {}).get("charges", [])
        ]
    return snapshot.get(section, [])


def csv_bytes(snapshot, section="observations"):
    output = io.StringIO(newline="")
    rows = csv_rows(snapshot, section)
    empty_fields = {
        "observations": ("response_id", "run_id", "unit_id", "model", "language"),
        "evaluation": ("response_id", "evaluation_id", "expected", "observed", "operational"),
        "findings": (
            "id",
            "response_id",
            "current_category",
            "current_severity",
            "authority_status",
        ),
        "evidence": (
            "finding_id",
            "evidence_id",
            "pdf_page",
            "section",
            "rule_id",
            "relationship",
            "excerpt",
        ),
        "metrics": ("id", "label", "numerator", "denominator", "value", "population"),
        "operations": ("metric", "value", "currency", "pricing_version"),
        "comparisons": ("id", "evaluation_id", "group_id", "group_type", "status", "members"),
        "case_studies": (
            "response_id",
            "evaluation_id",
            "scenario_id",
            "variant_id",
            "language",
            "model",
            "question",
            "response",
            "expected",
            "observed",
            "operational",
            "finding_ids",
        ),
    }
    fields = list(dict.fromkeys(key for row in rows for key in row)) or list(empty_fields[section])
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: spreadsheet_cell(
                    json.dumps(value, ensure_ascii=False)
                    if isinstance(value, (list, dict))
                    else value
                )
                for key, value in row.items()
            }
        )
    return output.getvalue().encode("utf-8-sig")


def pdf_bytes(snapshot, report_id, digest):
    rows = "".join(
        f"<tr><td>{escape(item['label'])}</td><td>{item['numerator']}</td><td>{item['denominator']}</td></tr>"
        for item in snapshot["metrics"]
    )
    title = escape(snapshot["experiment_name"] or "Scholarship guidance audit")
    finding_rows = "".join(
        f"<li>{escape(item['current_category'])} · {escape(item['current_severity'])} · "
        f"{escape(item['authority_status'])} · {escape(', '.join(filter(None, item['evidence_ids'])))}</li>"
        for item in snapshot.get("findings", [])
    )
    evidence_rows = "".join(
        f"<li>{escape(item['evidence_id'] or '')} · {escape(item['section'] or '')} "
        f"· PDF page {escape(item['pdf_page'] or 'unavailable')}<br>"
        f"{escape(item['excerpt'] or '')}</li>"
        for item in snapshot.get("evidence", [])[:12]
    )
    counts = snapshot.get("counts", {})
    distribution = "".join(
        f"<tr><td>{escape(item['label'])}</td><td>{round(100 * item['value'], 1)}%</td></tr>"
        for item in snapshot["metrics"]
        if item.get("value") is not None
    )
    comparisons = "".join(
        f"<li>{escape(str(item['group_type']))} · {escape(str(item['status']))} · "
        f"{item['scoped_members']} / {item['recorded_members']} recorded members</li>"
        for item in snapshot.get("comparisons", [])
    )
    findings_by_id = {item["id"]: item for item in snapshot.get("findings", [])}
    evidence_by_finding = {}
    for item in snapshot.get("evidence", []):
        evidence_by_finding.setdefault(item.get("finding_id"), []).append(item)
    case_parts = []
    for case in snapshot.get("case_studies", []):
        details = []
        for finding_id in case.get("finding_ids", []):
            finding = findings_by_id.get(finding_id)
            if finding:
                details.append(
                    f"<li>{escape(finding['current_category'])} · {escape(finding['authority_status'])} · {escape(finding_id)}</li>"
                )
            for ref in evidence_by_finding.get(finding_id, []):
                details.append(
                    f"<li>{escape(ref['evidence_id'] or '')} · PDF page {escape(ref['pdf_page'] or 'unavailable')} · {escape(ref['section'] or '')}<br>{escape(ref['excerpt'] or '')}</li>"
                )
        question = escape(case.get("question") or "Unavailable").replace("\n", "<br>")
        response = escape(case.get("response") or "Unavailable").replace("\n", "<br>")
        case_parts.append(
            f"<h3>{escape(case.get('language') or 'Unknown')} · {escape(case.get('model') or 'Unknown')}</h3>"
            f"<p>Response {escape(case['response_id'])} · Scenario {escape(case.get('scenario_id') or '')}</p>"
            f"<p>Applicant query<br>{question}</p><p>Model response<br>{response}</p>"
            f"<p>Expected: {escape(case.get('expected') or 'Unavailable')} · Observed: {escape(case.get('observed') or 'Unavailable')}</p>"
            f"<ul>{''.join(details) or '<li>No linked findings or evidence</li>'}</ul>"
        )
    operational_rows = "".join(
        f"<tr><td>{label}</td><td>{counts[key] if counts[key] is not None else 'Unavailable'}</td></tr>"
        for key, label in (
            ("planned", "Planned units"),
            ("attempts", "Attempts"),
            ("retries", "Retries"),
            ("truncated", "Truncated responses"),
            ("timeouts", "Timeouts"),
            ("median_latency_ms", "Median latency (ms)"),
            ("p95_latency_ms", "P95 latency (ms)"),
            ("input_tokens", "Input tokens"),
            ("output_tokens", "Output tokens"),
        )
        if key in counts
    )
    research_notice = (
        "<p><strong>Provisional draft research. Independent human validation is required.</strong></p>"
        if snapshot.get("scope", {}).get("draft")
        else ""
    )
    research_notes = "".join(
        f"<h3>{escape(item['title'])}</h3><p>{escape(item['text'])}</p>"
        for item in snapshot.get("research_notes", [])
    )
    research_section = (
        f"<h2>Research methodology and pilot comparison</h2>{research_notes}"
        if research_notes
        else ""
    )
    story = pymupdf.Story(
        f"<h1>Blindspot Audit Report</h1><h2>{title}</h2>"
        f"{research_notice}<p>{escape(snapshot['limitations'])}</p>{research_section}"
        "<h2>Eligibility and coverage</h2><table>"
        "<tr><th>Metric</th><th>Numerator</th><th>Denominator</th></tr>"
        f"{rows}</table><h2>Metric distribution</h2><table>{distribution}</table>"
        f"<h2>Controlled comparisons</h2><ul>{comparisons or '<li>Unavailable</li>'}</ul>"
        f"<h2>Findings and evidence references</h2><ul>{finding_rows}</ul>"
        f"<h2>Selected policy excerpts</h2><ul>{evidence_rows}</ul>"
        f"<h2>Operations</h2><table>{operational_rows}</table>"
        f"<h2>Multilingual case studies</h2>{''.join(case_parts) or '<p>Unavailable</p>'}"
        f"<h2>Reproducibility</h2><p>Report {report_id}</p>"
        f"<p>Snapshot SHA-256 {digest}</p><p>Metrics {escape(snapshot.get('metric_version', 'Unavailable'))}</p>",
        user_css="body {font-size: 11pt} h1 {color: #85310a} td,th {padding: 6pt}",
    )
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    page = pymupdf.paper_rect("a4")

    def rectangles(_number, _filled):
        return page, page + (48, 48, -48, -48), None

    story.write(writer, rectangles)
    writer.close()
    with pymupdf.open(stream=buffer.getvalue(), filetype="pdf") as document:
        for index, current in enumerate(document, 1):
            current.insert_text((48, page.height - 25), f"Blindspot | {index}", fontsize=9)
        return document.tobytes()


@router.get("/{report_id}/download")
def download(
    report_id: str,
    db: DB,
    user: Owner,
    format: Literal["pdf", "csv", "json"] = "json",
    section: CSVSection = "observations",
):
    report = owned(db, report_id, user.id)
    if format == "pdf":
        body, media = pdf_bytes(report.snapshot, report.id, report.digest), "application/pdf"
    elif format == "csv":
        body, media = csv_bytes(report.snapshot, section), "text/csv"
    else:
        body, media = (
            json.dumps(
                jsonable_encoder({"metadata": metadata(report), **report.snapshot}),
                ensure_ascii=False,
            ).encode(),
            "application/json",
        )
    return Response(
        body,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="blindspot-{report.id}{("-" + section) if format == "csv" else ""}.{format}"',
            "Cache-Control": "private, no-store",
        },
    )
