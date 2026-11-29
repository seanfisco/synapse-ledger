# Architecture — Synapse Ledger 1.0.0 Genesis

## Principles

1. Historical events cannot be silently modified or deleted.
2. Every event has deterministic canonical serialization and a
   cryptographic integrity hash, and references its predecessor.
3. Verification is independently reproducible. No LLM determines integrity.
4. Corrections are new events, never rewrites.
5. The ledger is a shared evidence service, not a bottleneck: each
   system keeps its own SQLite store and remains independently operable.

## Modules

- `core/event.py` — `LedgerEvent` and `AppendEventRequest` (Pydantic,
  schema_version "1.0", UTC timestamps).
- `core/canonical.py` — canonical bytes, `CANONICAL_VERSION = "1.0"`.
  Changing canonicalization rules requires a schema version bump.
- `core/hashing.py` — SHA-256, Merkle pair hashing.
- `core/chain.py` — predecessor linkage, sequence contiguity.
- `core/genesis.py` — genesis previous_hash = 64 zeroes.
- `storage/database.py` — `LedgerStore` interface + error types.
- `storage/sqlite_store.py` — active store. WAL mode, `BEGIN IMMEDIATE`
  atomic append, `sequence` UNIQUE, `event_id` PRIMARY KEY, source /
  checkpoint / signature tables, export/import with pre-verification.
- `storage/postgres_store.py` — stub, NOT CONNECTED. Same surface,
  same table shape, DDL documented in the file. Concurrency design:
  a ledger-head lock row / advisory lock inside one transaction.
- `verification/event_verifier.py` — one event vs expected predecessor.
- `verification/chain_verifier.py` — full chain; returns the first
  failing event and a reason (HASH_MISMATCH, PREVIOUS_HASH_MISMATCH,
  SEQUENCE_GAP). Also verifies Merkle checkpoints by recomputation.
- `verification/integrity_report.py` — evidence-bearing summary.
- `verification/replay_verifier.py` — deterministic replay inputs
  (ordered canonical event dicts) and replay-vs-stored comparison.
- `provenance/source_registry.py`, `lineage.py`, `evidence.py` —
  source registration, predecessor lineage back to genesis, and
  evidence references of the form
  `synapse-ledger:event:<id>:seq:<n>:hash:<hash>`.
- `security/signatures.py` — HMAC-SHA-256 over the event hash,
  stdlib only, key rotation metadata (old keys retained for verification).
- `security/permissions.py` — API-key gate; SAIL adapter UNINTEGRATED.
- `api/routes.py` — FastAPI app; a checkpoint and a signature are
  created for every appended event.

## Data flow (append)

Request → auth → BEGIN IMMEDIATE → duplicate check → read head
(sequence + hash) → build canonical event → SHA-256 → insert →
register source → commit → sign → checkpoint.

## Data flow (verify)

Read all events in sequence order → check sequence 1..N →
check each predecessor link → recompute each hash → report first
failure, or valid with verified count. Checkpoints are verified by
recomputing the Merkle root from the events in range.
