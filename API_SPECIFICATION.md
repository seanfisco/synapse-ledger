# API Specification — Synapse Ledger 1.0.0 Genesis

Base: `http://127.0.0.1:8000` (local). All endpoints except
`/api/v1/ledger/health` and `/` require header
`X-Api-Key: <SYNAPSE_API_KEY>`. Default key:
`synapse-local-only-change-me`.

## POST /api/v1/ledger/events

Append one event. Body (JSON):

```json
{
  "event_id": "UUID string, optional — generated if omitted",
  "event_type": "string",
  "source_id": "string",
  "actor_id": "string, e.g. 'agent:muse' or 'human:sean'",
  "payload": {},
  "timestamp": "UTC ISO-8601, optional — server time if omitted"
}
```

Response 200: the full `LedgerEvent` (CONTRACTS.md v1.0), with
server-assigned `sequence` (1-based), `previous_hash` and
`event_hash`. Response 401: UNAUTHORIZED. Response 409: duplicate
event_id or sequence collision. A signature and a Merkle checkpoint
are created for the appended event.

## GET /api/v1/ledger/events

Query: `limit` (default 100), `offset` (default 0),
`source_id`, `event_type`. Response: events in sequence order.

## GET /api/v1/ledger/events/{event_id}

Response 200: the event. 404: EVENT_NOT_FOUND.

## GET /api/v1/ledger/verify

Response: integrity report — `valid`, `verified_events`,
`failed_event`, `reason`, `event_count`, `head_hash`,
`checkpoints`, and `checkpoint_verifications` (each recomputed
Merkle root vs stored root). No event is modified.

## GET /api/v1/ledger/checkpoints

Response: stored checkpoints, each with `checkpoint_id`,
`from_sequence`, `to_sequence`, `event_count`, `merkle_root`,
`created_at`. A checkpoint is created for every appended event.

## GET /api/v1/ledger/provenance/{event_id}

Response: the event, its evidence reference, its full lineage
(event ids from sequence 1 to this event), `lineage_length`, and
its stored signature. 404 if the event does not exist.

## GET /api/v1/ledger/health

No key required. Response: service, version, schema_version,
mode APPEND_ONLY, storage `sqlite-wal`, postgres `NOT_CONNECTED`,
`event_count`, `head_hash`, `ledger_valid`, `verified_events`.
