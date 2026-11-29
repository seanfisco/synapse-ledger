# Threat Model — Synapse Ledger 1.0.0 Genesis

## Assets

Historical event records, their hash chain, Merkle checkpoints,
signatures, and the provenance that ties events to sources.

## Threats and mitigations

| Threat | Mitigation | Residual risk |
|---|---|---|
| Silent modification of a stored event | SHA-256 chain + verification detects any payload, hash or predecessor change (tested) | An attacker with write access to the SQLite file AND the ability to rewrite the whole chain from genesis could forge a new chain; detection requires an external checkpoint / exported hash held elsewhere. Mitigate by exporting and anchoring head hashes externally. |
| Silent deletion of an event | Sequence contiguity check + predecessor link break (tested) | Same whole-chain rewrite caveat as above. |
| Reordering | Sequence + predecessor checks (tested) | Same caveat. |
| Duplicate / replayed events | event_id PRIMARY KEY, duplicate append rejected with 409 (tested) | None known in Genesis. |
| Concurrent append corruption | BEGIN IMMEDIATE + lock, UNIQUE sequence (tested with 20 threads) | None known in Genesis. |
| Forged signature | HMAC-SHA-256 with a secret key; verification uses compare_digest | Key compromise forges signatures. Rotate the key and re-signing is not retroactive; old signatures remain verifiable under the retired key. Keep the key out of the repository and logs. |
| Unauthorized append | API key required; missing/invalid key → 401 (tested) | Shared key is a single secret; compromise gives append access. It does NOT give delete/rewrite access (no such endpoint exists). |
| Impersonated actor | actor_id is a recorded claim, not authenticated identity | Actor identity is NOT verified in Genesis. Do not treat actor_id as proof of who acted. A SAIL / identity adapter is required for that. |
| Hash integrity confused with identity | Documented: signatures bind hash to key_id only | Enforced by design; see SECURITY.md. |
| Database file loss / corruption | WAL mode, atomic transactions, recovery tested by reopening the DB | No backup is configured in Genesis. Follow RECOVERY_PROCEDURE.md. |
| Canonicalization drift | Versioned canonical rules (1.0); any change requires a schema bump | A silent change would break all verification — treat canonical.py as protected. |
| PostgreSQL stub mistaken for a connection | Every method raises NotConnectedError; health reports postgres NOT_CONNECTED | None if reports are read honestly. |

## Out of scope

Insider threat with full host access, network attacks on a
deployment (no TLS in Genesis), and availability / DDoS. Those
belong to the deployment environment and to Aegis, not to this
ledger.
