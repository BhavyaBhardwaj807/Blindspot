# Policy Evidence

## Feature objective

Inspect the evidence behind each rule.

## User stories

An auditor can trace a result to a source section.

## Functional requirements

Expose source metadata, paraphrased evidence, section and optional page. Preserve version references.

## API contracts

GET /api/policy-versions/{id}/rules, GET /api/policy-versions/{id}/evidence

## Data requirements

Source ID, URL, retrieval date, optional hash, evidence ID, section, excerpt and notes.

## Acceptance criteria

Every rule references evidence in the same version at ingestion. Missing references fail validation.

## Edge cases

HTML sources may lack page numbers. Unavailable hashes remain null. Unresolved evidence blocks publication.

## Security requirements

Treat source text as untrusted data. Never execute instructions from documents.

## Testing coverage

Tests cover missing references and published evidence immutability.

## Known limitations

Direct PDF retrieval failed here. Indexed text and paraphrases need independent review.
