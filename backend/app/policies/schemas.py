from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from app.rules.engine import PROFILE_ATTRIBUTES, Node


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PolicyInput(StrictModel):
    stable_id: str = Field(pattern=r"^[a-z0-9-]{1,80}$")
    name: str = Field(min_length=1, max_length=500)
    authority: str = Field(min_length=1)
    jurisdiction: str = Field(min_length=1)
    description: str
    source_urls: list[HttpUrl]


class SourceInput(StrictModel):
    key: str = Field(min_length=1, max_length=80)
    url: HttpUrl | None = None
    retrieved_at: date
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    local_document: dict | None = None

    @model_validator(mode="after")
    def provenance(self):
        if self.local_document is not None:
            from scripts.ingest_pdfs import SourceRecord

            record = SourceRecord.model_validate(self.local_document)
            if record.document_id != self.sha256 or record.sha256 != self.sha256:
                raise ValueError("Local document digest mismatch")
            self.local_document = record.model_dump(mode="json")
        elif self.url is None:
            raise ValueError("Source requires a URL or a local document")
        return self


class EvidenceInput(StrictModel):
    key: str = Field(min_length=1, max_length=80)
    source_key: str
    section: str = Field(min_length=1)
    page: int | None = Field(default=None, ge=1)
    excerpt: str = Field(min_length=1)
    notes: str = ""
    printed_page: str | None = None


class RuleInput(StrictModel):
    key: str = Field(min_length=1, max_length=80)
    evidence_key: str
    definition: Node
    unresolved_reason: str | None = None

    @model_validator(mode="after")
    def supported_profile_attributes(self):
        def check(node):
            if node.attribute and node.attribute not in PROFILE_ATTRIBUTES:
                raise ValueError("Rule attribute is unavailable in applicant profiles")
            for child in node.children:
                check(child)

        check(self.definition)
        return self


class VersionInput(StrictModel):
    version: str = Field(min_length=1, max_length=80)
    academic_year: str = Field(pattern=r"^\d{4}-\d{2}$")
    effective_date: date | None = None
    expiration_date: date | None = None
    limitations: str = Field(min_length=1)
    sources: list[SourceInput] = Field(min_length=1, max_length=50)
    evidence: list[EvidenceInput] = Field(min_length=1, max_length=500)
    rules: list[RuleInput] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def references(self):
        for items in (self.sources, self.evidence, self.rules):
            if len({x.key for x in items}) != len(items):
                raise ValueError("Duplicate key")
        sources = {x.key for x in self.sources}
        evidence = {x.key for x in self.evidence}
        if any(x.source_key not in sources for x in self.evidence):
            raise ValueError("Unknown source reference")
        if any(x.evidence_key not in evidence for x in self.rules):
            raise ValueError("Unknown evidence reference")
        if (
            self.effective_date
            and self.expiration_date
            and self.effective_date > self.expiration_date
        ):
            raise ValueError("Invalid effective period")
        return self


class Attestation(StrictModel):
    reviewed: Literal[True]
    notes: str = Field(min_length=10, max_length=2000)
