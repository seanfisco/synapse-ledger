# Build Report — Synapse Ledger 1.0.0 Genesis

Mission: BUILD 001 — SYNAPSE-001. Date: 2026-11-29. Spend: $0.
Contract: `../ecosystem/CONTRACTS.md` v1.0, section 2, followed exactly
(canonical JSON sorted keys, SHA-256 excluding event_hash, genesis
previous_hash 64 zeroes, UTC timestamps, corrections as new events).

## Files created (40, excluding .venv, __pycache__, .pytest_cache)

Source — `synapse_ledger/` (26 files):
`__init__.py`, `api/__init__.py`, `api/routes.py`, `api/schemas.py`,
`core/__init__.py`, `core/canonical.py`, `core/chain.py`,
`core/event.py`, `core/genesis.py`, `core/hashing.py`,
`provenance/__init__.py`, `provenance/evidence.py`,
`provenance/lineage.py`, `provenance/source_registry.py`,
`security/__init__.py`, `security/permissions.py`,
`security/signatures.py`, `storage/__init__.py`,
`storage/database.py`, `storage/postgres_store.py`,
`storage/sqlite_store.py`, `verification/__init__.py`,
`verification/chain_verifier.py`, `verification/event_verifier.py`,
`verification/integrity_report.py`, `verification/replay_verifier.py`

Top level (4 files): `main.py`, `requirements.txt`,
`docker-compose.yml` (written, NOT run — Docker unavailable),
`data/synapse.db` is a runtime-created empty database, not source.

Tests (2 files): `tests/test_core.py`, `tests/test_api.py`

Documents (10 files): `README.md`, `ARCHITECTURE.md`, `SECURITY.md`,
`THREAT_MODEL.md`, `API_SPECIFICATION.md`, `TEST_REPORT.md`,
`RECOVERY_PROCEDURE.md`, `BUILD_REPORT.md` (this file),
`KNOWN_LIMITATIONS.md`, plus `docker-compose.yml` counted above.

Total code + tests: 1,185 lines.

## Files modified

None. `~/workspace/your_files/sovereign-nexus/` was not touched.
No other project was touched. No existing file was modified.

## Tests

- Executed: 19, Passed: 19, Failed: 0, Skipped: 0 (run twice, same result).
- Coverage areas: canonical serialization, identical-input identical
  hash, payload modification, deletion, reordering, duplicate
  prevention, concurrent appends (20 threads), database recovery,
  genesis verification, checkpoint verification, signature
  verification + rotation, export/import integrity (tampered export
  rejected whole), Postgres stub labelled not connected, replay
  verifier, API auth, all seven endpoints, corrections as new events.

## Server smoke test

Uvicorn started on 127.0.0.1:8002 and 8003 with temporary databases
under /tmp. Health 200, unauthenticated append 401, authenticated
append 200 (sequence 1, genesis previous_hash, schema 1.0), GET by
id 200, verify valid=true with checkpoint verification valid=true,
checkpoints listed, provenance returned event + evidence + signature,
list returned 1 event. Servers stopped afterwards. (One smoke run
had a harness error in its own id-extraction step and was repeated
correctly; see TEST_REPORT.md.)

## Limitations

See KNOWN_LIMITATIONS.md. Material ones: SQLite only in practice
(PostgreSQL stub, NOT CONNECTED); single shared API key, no SAIL
integration (adapter UNINTEGRATED), actor identity is a recorded
claim not verified; no TLS / rate limiting / encryption at rest;
single node, no replication; signing-key registry is in-memory.
