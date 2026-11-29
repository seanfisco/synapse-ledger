# Synapse Ledger — 1.0.0 Genesis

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
# 19 passed, 0 failed, 0 skipped (verified 2026-11-29)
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
  report, replay verifier
- `synapse_ledger/provenance/` — source registry, lineage, evidence
- `synapse_ledger/security/` — HMAC-SHA-256 signatures + key rotation,
  permissions (SAIL adapter: UNINTEGRATED)
- `synapse_ledger/api/` — FastAPI routes and schemas
- `tests/` — test_core.py, test_api.py

## Documents

ARCHITECTURE.md, SECURITY.md, THREAT_MODEL.md,
API_SPECIFICATION.md, TEST_REPORT.md, RECOVERY_PROCEDURE.md,
BUILD_REPORT.md, KNOWN_LIMITATIONS.md.
