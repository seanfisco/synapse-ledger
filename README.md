# Synapse Ledger — 1.1.0 (Integration 1)

Immutable event, memory and provenance infrastructure. A
cryptographically verifiable, append-only event ledger providing
durable historical memory and provenance for an ecosystem of
autonomous software systems.

**This is a NEW reconstruction** based on the architectural
specification in the assignment and on the shared contracts in
`../ecosystem/CONTRACTS.md` (v1.0). It is not recovered original
source code, and it does not claim to be.

## Contract followed

CONTRACTS.md v1.0, section 2 (ledger event, schema_version "1.0"):
canonical JSON (sort_keys, separators `(",", ":")`,
ensure_ascii=False, allow_nan=False, UTF-8), SHA-256 over canonical
bytes with `event_hash` excluded, genesis previous_hash = 64 zeroes,
UTC timestamps, corrections as new events. No LLM determines integrity.
Integration Contract v1.0 governs cross-service behaviour
(contract_version `1.0`).

## SAIL integration (1.1.0)

SAIL records every governance decision here as a
`GOVERNANCE_DECISION` event (payload schema
`governance.decision/1.0`) through the existing append path. The
payload carries the full decision record: `decision_id`,
`principal_id`, `capability`, `resource_scope`, `decision`,
`policy_version`, `evidence_references`, `verification_status`,
`proof_reference`, `lease_id`, `correlation_id`,
`contract_version`, `payload_schema`, `message_id`. The event id
is the decision id, so re-submission is idempotent (a duplicate
event id returns 409 and creates no second event).

Validation on append (malformed events are rejected with a
contract §6 error envelope, HTTP 422):
- missing field, wrong type, or `decision_id` that is not a UUID
  or does not equal the append event id → `VALIDATION_FAILED`
- `decision` or `verification_status` outside its enum, or a
  client-supplied `event_hash` / `previous_hash` / `sequence`
  (chain values are server-assigned) → `EVIDENCE_INVALID`
- `contract_version` or `payload_schema` the ledger does not
  accept → `VERSION_UNSUPPORTED`

`GET /api/v1/ledger/events/{event_id}` returns the event with its
`event_hash`, `previous_hash`, `sequence`, and `schema_version` —
everything a caller needs to verify the event as evidence by
recomputing its content hash.

Note: Synapse does NOT consult SAIL before accepting an append.
The shared API key is the only gate and actor identity remains a
recorded claim. Enforcing SAIL authorization at append time is
future work (see KNOWN_LIMITATIONS.md). Aegis, Ralph5Ultra,
Oddkin, and Nexus are not connected in 1.1.0.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --port 8000 --host 127.0.0.1
```

Health: `GET /api/v1/ledger/health` (no key required).
All other endpoints require `X-Api-Key` (default
`synapse-local-only-change-me`; set `SYNAPSE_API_KEY` before any
non-local use). Database: SQLite WAL at `data/synapse.db` by default,
or `SYNAPSE_DB_PATH`. PostgreSQL is documented in
`synapse_ledger/storage/postgres_store.py` but NOT connected.

## Test it

```bash
.venv/bin/python -m pytest tests/ -q
# 28 passed, 0 failed, 0 skipped (verified 2026-11-29): 19 Genesis
# tests + 9 GOVERNANCE_DECISION validation tests (Integration 1)
```

## API

- POST /api/v1/ledger/events — append (auth required)
- GET /api/v1/ledger/events
- GET /api/v1/ledger/events/{event_id}
- GET /api/v1/ledger/verify
- GET /api/v1/ledger/checkpoints
- GET /api/v1/ledger/provenance/{event_id}
- GET /api/v1/ledger/health

## Layout

- `synapse_ledger/core/` — event, canonical, hashing, chain, genesis
- `synapse_ledger/storage/` — database interface, SQLite store (WAL),
  PostgreSQL store (stub, NOT CONNECTED)
- `synapse_ledger/verification/` — chain/event verifiers, integrity
  report, replay verifier, GOVERNANCE_DECISION validation
  (`verification/governance.py`)
- `synapse_ledger/provenance/` — source registry, lineage, evidence
- `synapse_ledger/security/` — HMAC-SHA-256 signatures + key rotation,
  permissions (Synapse does not consult SAIL on append in 1.1.0;
  see KNOWN_LIMITATIONS.md)
- `synapse_ledger/api/` — FastAPI routes and schemas, contract §6
  error envelope (`api/errors.py`)
- `tests/` — test_core.py, test_api.py, test_governance_decision.py

## Documents

ARCHITECTURE.md, SECURITY.md, THREAT_MODEL.md,
API_SPECIFICATION.md, TEST_REPORT.md, RECOVERY_PROCEDURE.md,
BUILD_REPORT.md, KNOWN_LIMITATIONS.md.
