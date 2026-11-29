"""SQLite store — WAL mode, atomic append via BEGIN IMMEDIATE.

Append is atomic: latest sequence + predecessor hash are read and the
new event inserted inside one immediate transaction, under a process
lock, so concurrent appends cannot collide on sequence or predecessor.
Duplicate event_ids are rejected; sequence is UNIQUE in the schema.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ..core.event import LedgerEvent
from ..core.genesis import GENESIS_PREVIOUS_HASH
from ..core.hashing import calculate_event_hash, merkle_pair_hash
from .database import DuplicateEventError, LedgerStore, SequenceCollisionError

SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger_events (
    event_id TEXT PRIMARY KEY,
    sequence INTEGER NOT NULL UNIQUE,
    event_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    payload TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL,
    schema_version TEXT NOT NULL DEFAULT '1.0'
);
CREATE TABLE IF NOT EXISTS checkpoints (
    checkpoint_id TEXT PRIMARY KEY,
    from_sequence INTEGER NOT NULL,
    to_sequence INTEGER NOT NULL,
    event_count INTEGER NOT NULL,
    merkle_root TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT '',
    first_seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS signatures (
    event_id TEXT PRIMARY KEY,
    key_id TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    signature TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _row_to_event(row) -> LedgerEvent:
    return LedgerEvent(
        event_id=uuid.UUID(row["event_id"]),
        sequence=row["sequence"],
        event_type=row["event_type"],
        source_id=row["source_id"],
        actor_id=row["actor_id"],
        timestamp=datetime.fromisoformat(row["timestamp"]),
        payload=json.loads(row["payload"]),
        previous_hash=row["previous_hash"],
        event_hash=row["event_hash"],
        schema_version=row["schema_version"],
    )


def merkle_root(hashes: list[str]) -> str:
    if not hashes:
        return GENESIS_PREVIOUS_HASH
    level = list(hashes)
    while len(level) > 1:
        nxt = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            nxt.append(merkle_pair_hash(left, right))
        level = nxt
    return level[0]


class SQLiteStore(LedgerStore):
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._conn.execute("PRAGMA busy_timeout=5000;")
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    # -- append ---------------------------------------------------------
    def append(self, request) -> LedgerEvent:
        with self._lock:
            cur = self._conn.cursor()
            try:
                cur.execute("BEGIN IMMEDIATE;")
                event_id = request.event_id or uuid.uuid4()
                cur.execute("SELECT 1 FROM ledger_events WHERE event_id=?", (str(event_id),))
                if cur.fetchone():
                    raise DuplicateEventError(f"duplicate event_id {event_id}")
                row = cur.execute("SELECT MAX(sequence) AS m, event_hash FROM ledger_events ORDER BY sequence DESC LIMIT 1").fetchone()
                # MAX + last hash: fetch last row explicitly (ORDER BY is authoritative)
                last = cur.execute("SELECT sequence, event_hash FROM ledger_events ORDER BY sequence DESC LIMIT 1").fetchone()
                if last is None:
                    sequence, previous_hash = 1, GENESIS_PREVIOUS_HASH
                else:
                    sequence, previous_hash = last["sequence"] + 1, last["event_hash"]
                timestamp = request.timestamp or datetime.now(timezone.utc)
                event = LedgerEvent(
                    event_id=event_id, event_type=request.event_type,
                    source_id=request.source_id, actor_id=request.actor_id,
                    timestamp=timestamp, sequence=sequence,
                    payload=request.payload, previous_hash=previous_hash,
                    event_hash="", schema_version="1.0",
                )
                event = event.model_copy(update={"event_hash": calculate_event_hash(event)})
                try:
                    cur.execute(
                        "INSERT INTO ledger_events (event_id, sequence, event_type, source_id, actor_id, timestamp, payload, previous_hash, event_hash, schema_version) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (str(event.event_id), event.sequence, event.event_type, event.source_id,
                         event.actor_id, event.timestamp.isoformat(), json.dumps(event.payload),
                         event.previous_hash, event.event_hash, event.schema_version),
                    )
                except sqlite3.IntegrityError as exc:
                    raise SequenceCollisionError(str(exc)) from exc
                cur.execute(
                    "INSERT OR IGNORE INTO sources (source_id, description, first_seen_at) VALUES (?,?,?)",
                    (event.source_id, "", timestamp.isoformat()),
                )
                self._conn.commit()
                return event
            except Exception:
                self._conn.rollback()
                raise

    # -- reads ----------------------------------------------------------
    def list_events(self, limit=100, offset=0, source_id=None, event_type=None):
        sql = "SELECT * FROM ledger_events"
        clauses, params = [], []
        if source_id:
            clauses.append("source_id=?"); params.append(source_id)
        if event_type:
            clauses.append("event_type=?"); params.append(event_type)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY sequence ASC LIMIT ? OFFSET ?"
        params += [limit, offset]
        return [_row_to_event(r) for r in self._conn.execute(sql, params)]

    def get_event(self, event_id):
        row = self._conn.execute("SELECT * FROM ledger_events WHERE event_id=?", (str(event_id),)).fetchone()
        return _row_to_event(row) if row else None

    def count(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]

    def latest(self):
        row = self._conn.execute("SELECT * FROM ledger_events ORDER BY sequence DESC LIMIT 1").fetchone()
        return _row_to_event(row) if row else None

    def export_events(self) -> list:
        return [e.model_dump(mode="json") for e in self.list_events(limit=10_000)]

    def import_events(self, events: list) -> dict:
        """Verify a full chain first, then import atomically. Tampered input is rejected whole."""
        from ..verification.chain_verifier import LedgerVerifier
        parsed = [LedgerEvent.model_validate(e) for e in events]
        parsed.sort(key=lambda e: e.sequence)
        report = LedgerVerifier().verify_chain(parsed)
        if not report["valid"]:
            return {"imported": 0, "valid": False, **report}
        with self._lock:
            cur = self._conn.cursor()
            try:
                cur.execute("BEGIN IMMEDIATE;")
                for event in parsed:
                    cur.execute("SELECT 1 FROM ledger_events WHERE event_id=?", (str(event.event_id),))
                    if cur.fetchone():
                        raise DuplicateEventError(f"duplicate event_id {event.event_id}")
                    cur.execute(
                        "INSERT INTO ledger_events (event_id, sequence, event_type, source_id, actor_id, timestamp, payload, previous_hash, event_hash, schema_version) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (str(event.event_id), event.sequence, event.event_type, event.source_id,
                         event.actor_id, event.timestamp.isoformat(), json.dumps(event.payload),
                         event.previous_hash, event.event_hash, event.schema_version),
                    )
                self._conn.commit()
                return {"imported": len(parsed), "valid": True, "verified_events": len(parsed)}
            except Exception:
                self._conn.rollback()
                raise

    # -- checkpoints / signatures ---------------------------------------
    def create_checkpoint(self) -> dict:
        events = self.list_events(limit=10_000)
        root = merkle_root([e.event_hash for e in events])
        checkpoint = {
            "checkpoint_id": str(uuid.uuid4()),
            "from_sequence": events[0].sequence if events else 0,
            "to_sequence": events[-1].sequence if events else 0,
            "event_count": len(events),
            "merkle_root": root,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._conn.execute(
            "INSERT INTO checkpoints VALUES (?,?,?,?,?,?)",
            (checkpoint["checkpoint_id"], checkpoint["from_sequence"], checkpoint["to_sequence"],
             checkpoint["event_count"], checkpoint["merkle_root"], checkpoint["created_at"]),
        )
        self._conn.commit()
        return checkpoint

    def list_checkpoints(self) -> list:
        rows = self._conn.execute("SELECT * FROM checkpoints ORDER BY created_at ASC").fetchall()
        return [dict(r) for r in rows]

    def store_signature(self, event_id, key_id, algorithm, signature) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO signatures VALUES (?,?,?,?,?)",
            (str(event_id), key_id, algorithm, signature, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    def get_signature(self, event_id):
        row = self._conn.execute("SELECT * FROM signatures WHERE event_id=?", (str(event_id),)).fetchone()
        return dict(row) if row else None

    def close(self):
        self._conn.close()
