# Recovery Procedure — Synapse Ledger 1.0.0 Genesis

## Principles

- Historical evidence is never rewritten during recovery. A
  recovered ledger is a new copy of the verified events, or the
  original file repaired only by re-appending verified events.
- Recovery must preserve evidence: keep the damaged file, export
  what verifies, and record the recovery as new events.

## 1. Detect

Run `GET /api/v1/ledger/verify`. A failure names the first invalid
event (`failed_event`) and a reason (HASH_MISMATCH,
PREVIOUS_HASH_MISMATCH, SEQUENCE_GAP). Do not trust any event at
or after the failed sequence.

## 2. Preserve

Copy the database file and its `-wal` / `-shm` files to a safe
location before touching anything:

```bash
cp data/synapse.db data/synapse.db.damaged-YYYYMMDD
cp data/synapse.db-wal data/synapse.db-wal.damaged-YYYYMMDD 2>/dev/null || true
```

## 3. Export what verifies

Using the store's export (which verifies the chain before import
elsewhere), or by reading events up to the last verified sequence:

```python
from synapse_ledger.storage.sqlite_store import SQLiteStore
from synapse_ledger.verification.chain_verifier import LedgerVerifier
store = SQLiteStore("data/synapse.db")
events = store.list_events(limit=10000)
report = LedgerVerifier().verify_chain(events)
good = events[:report["verified_events"]]
```

## 4. Rebuild

Create a fresh database and import only the verified events
(`import_events` re-verifies the whole chain and rejects tampered
input whole). The rebuilt ledger has the same event ids, hashes
and sequences as the verified prefix.

## 5. Record the recovery

Append a new event of type `LEDGER_RECOVERY` recording the failed
event, the reason, the verified prefix length, and the location of
the preserved damaged file. Recovery is itself evidence, not a
silent fix.

## 6. Re-anchor

Compare the rebuilt head hash with any externally held checkpoint
or exported head hash. If they differ, the recovery is incomplete
— stop and investigate; do not present the rebuilt ledger as
verified. If no external anchor exists, say so plainly.

## Database recovery (crash / unclean shutdown)

SQLite WAL mode recovers on reopen: the test
`test_database_recovery` closes and reopens the store and verifies
both events are present and the chain is valid. If the process died
mid-append, the transaction either committed whole or rolled back;
a partially written event cannot appear, because append is one
immediate transaction.
