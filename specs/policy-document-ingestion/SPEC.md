# Policy Document Ingestion

## Feature objective

Preserve the evidence behind policy drafts.

## User stories

A policy administrator can identify the source edition, inspect its pages and check its hash.

## Functional requirements

Archive by SHA-256. Extract page text and layout blocks, with optional OCR and table detection. Match local rule excerpts by page and normalized whitespace.

## API contracts

Use the local ingestion and policy import commands documented in README. Policy versions and evidence are readable through the existing library.

## Data requirements

Keep original PDF bytes and extraction out of Git. Store provenance, filename, document hash, edition and physical page references.

## Acceptance criteria

Duplicate inputs resolve to one archived object. Archived bytes remain unchanged. Imported sources stay pending human review.

## Edge cases

Scanned pages require review. Preserve aliases and distinguish edition from assigned academic year.

## Security requirements

Treat PDFs as data. Enforce input size limits and use local processing.

## Testing coverage

PDF archive and idempotent policy import tests.

## Known limitations

Swanath applicability, PMSS transcription and SSSJKL lateral entry remain pending.
