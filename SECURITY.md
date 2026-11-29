# Security — Synapse Ledger 1.0.0 Genesis

## Controls

- **Append-only.** No endpoint deletes or rewrites an event. The
  schema has no UPDATE/DELETE path in the store. Corrections are new
  events referencing the corrected event.
- **Authorization.** Appends require `X-Api-Key`
  (`SYNAPSE_API_KEY`, default a local dev key — change it before any
  non-local use). Reads require the same key except `/health`.
  Missing actor → denied. There is no anonymous append.
- **Integrity.** SHA-256 over canonical JSON, predecessor chaining,
  sequence UNIQUE, event_id PRIMARY KEY. Tampering, deletion and
  reordering are all detected by verification (tested).
- **Signatures.** HMAC-SHA-256 over the event hash, key_id recorded
  per event. Hash integrity is not proof of actor identity — the
  signature binds the hash to a key, and the actor is recorded
  separately in the event.
- **Key rotation.** Old keys are retained with RETIRED status and
  retired_at, so signatures made before rotation still verify.
  Rotation metadata never includes secrets.
- **Concurrency.** `BEGIN IMMEDIATE` + process lock; sequence
  collisions and duplicate event_ids are rejected with 409.
- **Fail closed.** A verification failure reports the first invalid
  event and a reason; it never returns a partial "valid".
- **No SAIL integration yet.** The permissions module records
  `SAIL_ADAPTER_STATUS = "UNINTEGRATED"`. No governance decision is
  claimed. A SAIL adapter must be added explicitly when SAIL exists.

## What is NOT in Genesis

- No TLS / production auth (shared API key only, local use).
- No PostgreSQL connection (stub only).
- No multi-node replication or consensus.
- No encryption at rest beyond the filesystem (SQLite file).
- No rate limiting.

See KNOWN_LIMITATIONS.md and THREAT_MODEL.md.
