# Known Limitations — Synapse Ledger 1.1.0 (Integration 1)

1. **SQLite only in practice.** PostgreSQL is documented and its
   store is an explicit stub that raises NotConnectedError. No
   PostgreSQL server was configured or used.
2. **Single shared API key, no SAIL enforcement on append.**
   Append and read share one key; there is no role separation, and
   Synapse does not consult SAIL before accepting an append — SAIL
   records decisions here, but Synapse does not require a SAIL
   decision for an append. Actor identity is a recorded claim, not
   verified. Enforcing SAIL authorization at append time is future
   work.
3. **No TLS, no rate limiting, no encryption at rest** beyond the
   filesystem. Local use only as shipped.
4. **Single node, no replication or consensus.** A whole-chain
   rewrite by someone with full host/file access would not be
   detectable from inside the ledger alone — external checkpoints
   / exported head hashes are the mitigation (see THREAT_MODEL.md).
5. **Checkpoints are per-append** (one per event) in Genesis; there
   is no configurable checkpoint interval yet.
6. **No backup is configured.** Follow RECOVERY_PROCEDURE.md.
7. **In-memory key registry.** Signing keys live in process memory;
   rotation metadata is not persisted to the database in Genesis.
   Signatures themselves are persisted per event.
8. **SAIL is connected (1.1.0); Aegis, Ralph5Ultra, Oddkin, and
   Nexus are not.** SAIL records GOVERNANCE_DECISION events here.
   No other service integration exists yet (Phase 2,
   Integrations 2–5).
