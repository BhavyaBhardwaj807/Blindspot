import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Evidence, PolicySource, PolicyVersion, Rule
from app.policies.schemas import VersionInput


def content_hash(data: VersionInput) -> str:
    payload = data.model_dump(mode="json")
    for key, field in (("sources", "local_document"), ("evidence", "printed_page")):
        for item in payload[key]:
            if item[field] is None:
                del item[field]
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def write_contents(db: Session, version: PolicyVersion, data: VersionInput):
    # Only called for a newly created or locked draft version.
    sources = {}
    for item in data.sources:
        source = PolicySource(
            version_id=version.id,
            url=str(item.url) if item.url else None,
            local_document=item.local_document,
            retrieved_at=item.retrieved_at.isoformat(),
            sha256=item.sha256,
        )
        db.add(source)
        db.flush()
        sources[item.key] = source.id
    evidence = {}
    for item in data.evidence:
        row = Evidence(
            version_id=version.id,
            stable_id=item.key,
            source_id=sources[item.source_key],
            section=item.section,
            page=item.page,
            printed_page=item.printed_page,
            excerpt=item.excerpt,
            notes=item.notes,
        )
        db.add(row)
        db.flush()
        evidence[item.key] = row.id
    for item in data.rules:
        db.add(
            Rule(
                version_id=version.id,
                stable_id=item.key,
                evidence_id=evidence[item.evidence_key],
                definition=item.definition.model_dump(),
                unresolved_reason=item.unresolved_reason,
            )
        )
    db.flush()


def create_version(db: Session, policy_id: str, data: VersionInput):
    version = PolicyVersion(
        policy_id=policy_id,
        version=data.version,
        academic_year=data.academic_year,
        effective_date=str(data.effective_date) if data.effective_date else None,
        expiration_date=str(data.expiration_date) if data.expiration_date else None,
        limitations=data.limitations,
        content_hash=content_hash(data),
        status="DRAFT",
    )
    db.add(version)
    db.flush()
    write_contents(db, version, data)
    return version


def locked_version(db: Session, version_id: str):
    version = db.scalar(
        select(PolicyVersion).where(PolicyVersion.id == version_id).with_for_update()
    )
    if version is None:
        raise HTTPException(404, "Policy version not found")
    return version


def replace_draft(db: Session, version: PolicyVersion, data: VersionInput):
    if version.status != "DRAFT":
        raise HTTPException(409, "Only drafts may be edited")
    if version.version != data.version:
        raise HTTPException(409, "Version identifier cannot be changed")
    db.execute(delete(Rule).where(Rule.version_id == version.id))
    db.execute(delete(Evidence).where(Evidence.version_id == version.id))
    db.execute(delete(PolicySource).where(PolicySource.version_id == version.id))
    version.academic_year = data.academic_year
    version.effective_date = str(data.effective_date) if data.effective_date else None
    version.expiration_date = str(data.expiration_date) if data.expiration_date else None
    version.limitations = data.limitations
    version.content_hash = content_hash(data)
    write_contents(db, version, data)
