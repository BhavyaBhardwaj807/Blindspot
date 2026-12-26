"""Inventory user-supplied policy PDFs without promoting policy versions."""

import argparse
import hashlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import pymupdf
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data/policy_documents"
MAX_BYTES = 25 * 1024 * 1024
MAX_PAGES = 250


def archive_path(path):
    if os.name != "nt":
        return path
    # Content-addressed directory names can exceed the Win32 path limit.
    absolute = str(path.resolve())
    if absolute.startswith("\\\\?\\"):
        return Path(absolute)
    if absolute.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + absolute[2:])
    return Path("\\\\?\\" + absolute)


def verify_local_excerpts(version, *, require_archive=False):
    """Check exact text after normalizing layout whitespace."""
    for source in version.sources:
        if not source.local_document:
            continue
        pdf = archive_path(STORE) / source.sha256 / "source.pdf"
        if not pdf.is_file():
            if require_archive:
                raise ValueError("Local document archive is unavailable")
            continue
        data = pdf.read_bytes()
        if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != source.sha256:
            raise ValueError("Local document failed integrity check")
        pages = extract(data)
        for item in version.evidence:
            if item.source_key != source.key:
                continue
            if not item.page or item.page > len(pages):
                raise ValueError(f"Invalid physical page for {item.key}")
            if " ".join(item.excerpt.split()) not in " ".join(pages[item.page - 1]["text"].split()):
                raise ValueError(f"Excerpt not found on the referenced PDF page: {item.key}")


class SourceRecord(BaseModel):
    document_id: str
    original_filename: str
    stored_filename: str
    storage_path: str
    sha256: str
    size_bytes: int
    page_count: int
    ingestion_timestamp: datetime
    provenance: str = "project_owner_supplied"
    verification_status: str = "HUMAN_REVIEW_REQUIRED"
    uncertain_pages: list[int]
    document_type: str | None = None
    scheme: str | None = None
    issuing_authority: str | None = None
    academic_year: str | None = None
    publication_date: str | None = None
    official_url: str | None = None


def extract(data, *, ocr=False, tables=False):
    if not data.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF signature")
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass or pdf.is_repaired or not 1 <= len(pdf) <= MAX_PAGES:
            raise ValueError("Encrypted, repaired or out-of-range PDF")
        pages = []
        for index, page in enumerate(pdf, start=1):
            body = page.get_text(sort=True)
            textpage = None
            if ocr and len(body.strip()) < 60:
                try:
                    textpage = page.get_textpage_ocr(language="eng", dpi=220, full=True)
                    body = page.get_text(sort=True, textpage=textpage)
                except (RuntimeError, ValueError):
                    textpage = None
            blocks = [
                block[:5] for block in page.get_text("blocks", textpage=textpage) if block[6] == 0
            ]
            headings = [
                line.strip()
                for line in body.splitlines()
                if re.match(
                    r"^\s*(?:\d+(?:\.\d+)*[.)]?\s+)?(?:eligibility|renewal|documents|procedure|conditions|exclusions)\b",
                    line,
                    re.I,
                )
            ]
            pages.append(
                {
                    "pdf_page": index,
                    "page_label": page.get_label() or None,
                    "text": body,
                    "blocks": blocks,
                    "heading_candidates": headings,
                    "tables": [table.extract() for table in page.find_tables().tables]
                    if tables and textpage is None and body.strip()
                    else [],
                    "ocr_used": textpage is not None,
                    "needs_review": textpage is not None
                    or len(body.strip()) < 60
                    or "\ufffd" in body,
                }
            )
        return pages


def ingest(paths, *, store=STORE, dry_run=False, annotations=None, ocr=False, tables=False):
    store = archive_path(store)
    seen = set()
    results = []
    for path in sorted(paths):
        try:
            with path.open("rb") as handle:
                data = handle.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("File exceeds 25 MiB")
            digest = hashlib.sha256(data).hexdigest()
            directory = store / digest
            source = directory / "source.pdf"
            extracted = directory / "pages.json"
            metadata = directory / "metadata.json"
            archived = source.is_file() and extracted.is_file() and metadata.is_file()
            if archived and hashlib.sha256(source.read_bytes()).hexdigest() != digest:
                raise ValueError("Stored copy failed hash validation")
            status = (
                "duplicate"
                if archived or digest in seen
                else "validated"
                if dry_run
                else "imported"
            )
            if archived and not (ocr or tables):
                record = SourceRecord.model_validate_json(metadata.read_text(encoding="utf-8"))
            else:
                pages = extract(data, ocr=ocr, tables=tables)
                record = SourceRecord(
                    document_id=digest,
                    original_filename=path.name,
                    stored_filename=source.name,
                    storage_path=f"policy_documents/{digest}/source.pdf",
                    sha256=digest,
                    size_bytes=len(data),
                    page_count=len(pages),
                    ingestion_timestamp=datetime.now(UTC),
                    uncertain_pages=[p["pdf_page"] for p in pages if p["needs_review"]],
                    **(annotations or {}).get(digest, {}),
                )
                if archived:
                    record = SourceRecord.model_validate_json(metadata.read_text(encoding="utf-8"))
                    record.uncertain_pages = [p["pdf_page"] for p in pages if p["needs_review"]]
                if not dry_run:
                    directory.mkdir(parents=True, exist_ok=True)
                    if not archived:
                        source.write_bytes(data)
                    extracted.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
                    metadata.write_text(record.model_dump_json(indent=2), encoding="utf-8")
            seen.add(digest)
            results.append(
                {**record.model_dump(mode="json"), "input_filename": path.name, "result": status}
            )
        except (ValueError, OSError, RuntimeError) as exc:
            results.append({"input_filename": path.name, "result": "invalid", "reason": str(exc)})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data/raw_policies")
    parser.add_argument("--files", nargs="+", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--annotations", type=Path)
    parser.add_argument(
        "--ocr", action="store_true", help="Try installed Tesseract on image-only pages"
    )
    parser.add_argument("--tables", action="store_true", help="Extract tables from the text layer")
    args = parser.parse_args()
    if not args.files and not args.input_dir.is_dir():
        parser.error("Supply --files or an existing --input-dir")
    annotations = (
        json.loads(args.annotations.read_text(encoding="utf-8")) if args.annotations else {}
    )
    results = ingest(
        args.files or list(args.input_dir.glob("*.pdf")),
        dry_run=args.dry_run,
        annotations=annotations,
        ocr=args.ocr,
        tables=args.tables,
    )
    report = json.dumps(results, indent=2, ensure_ascii=False)
    if args.report:
        args.report.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)
    return int(any(row["result"] == "invalid" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
