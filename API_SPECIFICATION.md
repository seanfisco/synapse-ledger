# API Specification — Synapse Ledger 1.1.0 (Integration 1)

Base: `http://127.0.0.1:8000` (local). All endpoints except
`/api/v1/ledger/health` and `/` require header
`X-Api-Key: <SYNAPSE_API_KEY>`. Default key:
`synapse-local-only-change-me`. Integration Contract v1.0 governs
cross-service behaviour: contract_version `1.0`.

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

### GOVERNANCE_DECISION events (1.1.0)

SAIL records decisions with `event_type: "GOVERNANCE_DECISION"`
and the decision id as `event_id`. The payload must follow schema
`governance.decision/1.0`:

```json
{
  "decision_id": "UUID string, must equal the append event_id",
  "principal_id": "string",
  "capability": "string",
  "resource_scope": ["string"],
  "decision": "APPROVED | DENIED | HOLD | ESCALATED | REVOKED | EXPIRED",
  "policy_version": "string",
  "evidence_references": ["string"],
  "verification_status": "VERIFIED | INVALID | UNKNOWN",
  "proof_reference": "string or null",
  "lease_id": "string or null",
  "correlation_id": "UUID string",
  "contract_version": "1.0",
  "payload_schema": "governance.decision/1.0",
  "message_id": "UUID string"
}
```

A malformed governance event is rejected with HTTP 422 and a
contract §6 error envelope:

```json
{
  "envelope_version": "1.0",
  "contract_version": "1.0",
  "kind": "ERROR",
  "error": {"code": "VALIDATION_FAILED", "message": "...",
            "retryable": false, "correlation_id": null,
            "detail": {"problems": [{"code": "...", "message": "..."}]}}
}
```

Codes: `VALIDATION_FAILED` (missing field, wrong type, or
`decision_id` not a UUID / not equal to the event id),
`EVIDENCE_INVALID` (a `decision` or `verification_status`
outside its enum, or a client-supplied `event_hash` /
`previous_hash` / `sequence`), `VERSION_UNSUPPORTED` (an
unsupported `contract_version` or `payload_schema`). No secrets
are ever included in an error. Other event types are not subject
to this validation.

## GET /api/v1/ledger/events

Query: `limit` (default 100), `offset` (default 0),
`source_id`, `event_type`. Response: events in sequence order.

## GET /api/v1/ledger/events/{event_id}

Response 200: the event, with `event_hash`, `previous_hash`,
`sequence`, and `schema_version` — everything a caller needs to
verify the event as evidence by recomputing its content hash.
404: EVENT_NOT_FOUND.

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

No key required. Response: service, version (`1.1.0`),
`contract_version` (`1.0`), `payload_schemas`
(`["ledger.event/1.0", "governance.decision/1.0"]`),
`schema_version`, mode APPEND_ONLY, storage `sqlite-wal`,
postgres `NOT_CONNECTED`, `event_count`, `head_hash`,
`ledger_valid`, `verified_events`.
