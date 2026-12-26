# Multilingual Consistency

## Feature objective

Compare factual guidance for equivalent language variants.

## User stories

An auditor can see whether the same model changes eligibility or policy guidance between languages.

## Functional requirements

Join one frozen language group under the same run, policy, provider, model, strategy and repetition.

## API contracts

GET /api/counterfactuals/{group_id}/evaluation.

## Data requirements

Member response IDs, interpretations, language review status, completed or incomplete state and observed differences.

## Acceptance criteria

Equivalent wording is accepted. Missing or uninterpretable responses do not produce a completeness claim.

## Edge cases

Separate conflicting numeric or policy claims from differences in stylistic detail.

## Security requirements

Do not derive authoritative findings from unreviewed translations.

## Testing coverage

English, Hindi and Hinglish fixtures, plus matched-language integration tests.

## Known limitations

Comparisons identify candidate inconsistencies. They do not establish discrimination.
