import csv
import io
import unicodedata

import pymupdf

from app.reports import csv_bytes, pdf_bytes


def records(snapshot, section):
    return list(csv.DictReader(io.StringIO(csv_bytes(snapshot, section).decode("utf-8-sig"))))


def test_evaluation_csv_contains_only_revision_bearing_observations():
    snapshot = {
        "observations": [
            {"response_id": "r1", "evaluation_id": "v1", "observed": "पात्र"},
            {"response_id": "r2", "evaluation_id": None},
        ]
    }
    assert records(snapshot, "evaluation") == [
        {
            "response_id": "r1",
            "evaluation_id": "v1",
            "expected": "",
            "observed": "पात्र",
            "operational": "",
        }
    ]


def test_evidence_csv_escapes_formula_and_preserves_hindi():
    snapshot = {"evidence": [{"finding_id": "f", "excerpt": " =पात्र()"}]}
    assert records(snapshot, "evidence") == [{"finding_id": "f", "excerpt": "' =पात्र()"}]


def test_operations_csv_preserves_distinct_currency_and_pricing():
    snapshot = {
        "counts": {"attempts": 3},
        "operations": {
            "charges": [
                {
                    "kind": "estimated",
                    "amount": "0.032",
                    "currency": "USD",
                    "pricing_version": "verified-1",
                },
                {"kind": "reported", "amount": "3.50", "currency": "INR", "pricing_version": None},
            ]
        },
    }
    rows = records(snapshot, "operations")
    assert [(r["currency"], r["pricing_version"], r["value"]) for r in rows] == [
        ("", "", "3"),
        ("USD", "verified-1", "0.032"),
        ("INR", "", "3.50"),
    ]


def test_historical_pdf_prints_saved_version_and_paginates_evidence():
    snapshot = {
        "experiment_name": "छात्रवृत्ति परीक्षण",
        "limitations": "Draft cohort.",
        "metric_version": "saved-definitions-1",
        "metrics": [],
        "evidence": [
            {
                "evidence_id": str(i),
                "section": "Eligibility",
                "pdf_page": "2",
                "excerpt": "Eligibility requires documented enrollment. " * 24,
            }
            for i in range(12)
        ],
    }
    with pymupdf.open(stream=pdf_bytes(snapshot, "report", "digest"), filetype="pdf") as document:
        assert len(document) > 1
        assert all(f"Blindspot | {n}" in page.get_text() for n, page in enumerate(document, 1))
        extracted = unicodedata.normalize("NFKC", "".join(page.get_text() for page in document))
        assert "saved-definitions-1" in extracted
