# Live Experiment Progress

## Feature objective

Stream durable execution progress for an authenticated run.

## User stories

A frontend can observe a run and resume after losing its connection.

## Functional requirements

Stream SSE from persisted events with lifecycle counts, heartbeats, replay and termination.

## API contracts

GET /api/experiments/{id}/events with bearer authorization, optional run_id, and Last-Event-ID header. GET /progress for a snapshot.

## Data requirements

Each event has a monotonic ID, event name, run and experiment IDs, state, time, unit counts and completion percentage.

## Acceptance criteria

Resume strictly after the supplied event cursor. Return a terminal snapshot when work completes.

## Edge cases

Reconnect with the same run ID after a 60-second stream ends. SSE replay uses bounded batches.

## Security requirements

Keep bearer tokens in headers and deny all cross-user event access.

## Testing coverage

Tests replay SSE, reconnect after a stored ID and reject another user's stream.

## Known limitations

SSE carries run progress. Raw text is available in the response API.

## Frontend behavior

The frontend sends a same-origin authenticated fetch, resumes from the last event ID, deduplicates received events and falls back to polling.
