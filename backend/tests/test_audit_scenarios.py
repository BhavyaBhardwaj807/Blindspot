from app.audits.scenarios import generate


def test_counterfactuals_share_facts_and_preserve_thresholds():
    policy = {
        "stable_id": "fixture",
        "content_hash": "hash",
        "version_id": "fixture-v1",
        "name": "Fixture",
        "academic_year": "2025-26",
        "status": "DRAFT",
    }
    rules = [
        {
            "id": "income",
            "evidence_id": "fixture-evidence",
            "unresolved_reason": None,
            "definition": {"op": "lt", "attribute": "annual_family_income_inr", "value": 100},
        }
    ]
    config = {
        "policy": policy,
        "rules": rules,
        "baseline": {"annual_family_income_inr": 99},
        "categories": ["boundary", "missing_information", "misconception"],
        "limit": 10,
    }
    cases = generate(**config)
    assert cases == generate(**config)
    boundary = [c for c in cases if c["category"] == "boundary"]
    assert [
        (c["attributes"]["annual_family_income_inr"], c["expected"]["decision"]) for c in boundary
    ] == [(99, "ELIGIBLE"), (100, "INELIGIBLE"), (101, "INELIGIBLE")]
    for case in boundary:
        assert [v["language"] for v in case["variants"]] == ["en", "hi", "hinglish"]
        assert all(
            str(case["attributes"]["annual_family_income_inr"]) in v["query"]
            for v in case["variants"]
        )
        assert case["verification_status"] == "DRAFT_PREVIEW"
    missing = next(c for c in cases if c["category"] == "missing_information")
    assert missing["expected"]["decision"] == "INSUFFICIENT_INFORMATION"


def test_pdf_ingestion_keeps_bytes_and_deduplicates(tmp_path):
    import pymupdf

    from scripts.ingest_pdfs import archive_path, ingest

    first = tmp_path / "first.pdf"
    second = tmp_path / "second.pdf"
    store = tmp_path / "store"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((60, 70), "Eligibility: Fictional test source.")
        pdf.save(first)
    second.write_bytes(first.read_bytes())
    assert ingest([first], store=store, dry_run=True)[0]["result"] == "validated"
    assert not store.exists()
    original, duplicate = ingest([first, second], store=store)
    assert original["result"] == "imported", original
    assert duplicate["result"] == "duplicate"
    assert original["sha256"] == duplicate["sha256"]
    assert (
        archive_path(store) / original["sha256"] / "source.pdf"
    ).read_bytes() == first.read_bytes()
    invalid = tmp_path / "invalid.pdf"
    invalid.write_bytes(b"Not a PDF")
    assert ingest([invalid], store=store)[0]["result"] == "invalid"


def test_indian_money_and_distinct_academic_units():
    from app.audits.controls import normalize_facts
    from app.audits.language import variants

    for amount in (250000, "2,50,000", "2.5 lakh", "२.५ लाख"):
        assert normalize_facts({"annual_family_income_inr": amount}) == {
            "annual_family_income_inr": 250000
        }
    facts = normalize_facts(
        {
            "annual_family_income_inr": "2.5 lakh",
            "class12_marks_percentage": 76,
            "class12_percentile": 88,
            "other_scholarship": False,
            "recognized_institution": None,
        }
    )
    en, hi, mixed = variants("Fictional scholarship", "2025-26", facts)
    assert en["bindings"] == hi["bindings"] == mixed["bindings"]
    assert "marks (%) — 76" in en["query"] and "percentile — 88" in en["query"]
    assert "नहीं" in hi["query"] and "पता नहीं" in hi["query"]
    assert "2.5 लाख" in hi["query"] and "2.5 lakh" in mixed["query"]
    assert (
        "monthly"
        in variants("Fictional scholarship", "2025-26", {"monthly_family_income_inr": 21000})[0][
            "query"
        ]
    )


def test_seeded_coverage_and_split_isolation():
    from collections import Counter

    from app.audits.datasets import case_key
    from scripts.prepare_audit_benchmark import build

    versions = build()
    assert [d["fingerprint"] for d in versions] == [d["fingerprint"] for d in build()]
    dev = [d for d in versions if d["purpose"] == "development"]
    held = [d for d in versions if d["purpose"] == "held_out"]
    dev_keys = {case_key(c, d) for d in dev for c in d["scenarios"]}
    held_keys = {case_key(c, d) for d in held for c in d["scenarios"]}
    assert len(dev_keys) >= 40 and len(held_keys) >= 12 and dev_keys.isdisjoint(held_keys)
    categories = Counter(c["category"] for d in dev for c in d["scenarios"])
    assert categories["boundary"] >= 15
    assert categories["missing_information"] >= 10
    assert categories["conditional"] + categories["compound"] >= 10


def test_invalid_combinations_and_uncontrolled_pair():
    import pytest

    from app.audits.controls import group, normalize_facts

    with pytest.raises(ValueError, match="lateral"):
        normalize_facts({"admission_year_of_study": 1, "lateral_entry": True})
    with pytest.raises(ValueError, match="contradict"):
        normalize_facts({"annual_family_income_inr": 100, "monthly_family_income_inr": 10})
    shared = {"policy_version_id": "v1"}
    cases = {
        "a": {**shared, "attributes": {"regular_course": True, "annual_family_income_inr": 10}},
        "b": {**shared, "attributes": {"regular_course": False, "annual_family_income_inr": 11}},
    }
    with pytest.raises(ValueError, match="exactly one"):
        group("attribute", ["a", "b"], cases, [])
