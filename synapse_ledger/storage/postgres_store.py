"""PostgreSQL store — STUB, NOT CONNECTED in Genesis.

This file is the PostgreSQL-compatible architecture: the same
LedgerStore surface as SQLiteStore, the same table shape, and the
DDL needed to create it. It is NOT a working connection — no
PostgreSQL server or DATABASE_URL is configured in this environment,
and no claim is made that one was used. Any call raises
NotConnectedError until a real server is configured.

PostgreSQL DDL (compatible with the SQLite schema in sqlite_store.py):

    CREATE TABLE ledger_events (
        event_id UUID PRIMARY KEY,
        sequence BIGINT NOT NULL UNIQUE,
        event_type TEXT NOT NULL,
        source_id TEXT NOT NULL,
        actor_id TEXT NOT NULL,
        timestamp TIMESTAMPTZ NOT NULL,
        payload JSONB NOT NULL,
        previous_hash CHAR(64) NOT NULL,
        event_hash CHAR(64) NOT NULL,
        schema_version TEXT NOT NULL DEFAULT '1.0'
    );
    CREATE TABLE checkpoints (
        checkpoint_id UUID PRIMARY KEY,
        from_sequence BIGINT NOT NULL,
        to_sequence BIGINT NOT NULL,
        event_count INT NOT NULL,
        merkle_root CHAR(64) NOT NULL,
        created_at TIMESTAMPTZ NOT NULL
    );
    CREATE TABLE sources (
        source_id TEXT PRIMARY KEY,
        description TEXT NOT NULL DEFAULT '',
        first_seen_at TIMESTAMPTZ NOT NULL
    );
    CREATE TABLE signatures (
        event_id UUID PRIMARY KEY,
        key_id TEXT NOT NULL,
        algorithm TEXT NOT NULL,
        signature TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL
    );

Concurrency in PostgreSQL: append inside one transaction, using
SELECT ... FOR UPDATE on a single-row ledger-head lock row (or an
advisory lock), allocating the next sequence from MAX(sequence)+1
under that lock — the equivalent of SQLite's BEGIN IMMEDIATE.
"""
from __future__ import annotations

from .database import LedgerStore, NotConnectedError

_NOT_CONNECTED = (
    "PostgreSQL store is NOT CONNECTED in Genesis: no PostgreSQL server "
    "or DATABASE_URL is configured in this environment. SQLite is the "
    "active store. Configure a server and implement the connection in "
    "PostgresStore before using it."
)


class PostgresStore(LedgerStore):
    """Explicit stub. Every method raises NotConnectedError."""

    def __init__(self, dsn: str | None = None):
        self.dsn = dsn
        self.connected = False

    def _raise(self):
        raise NotConnectedError(_NOT_CONNECTED)

    def append(self, request): self._raise()
    def list_events(self, limit=100, offset=0, source_id=None, event_type=None): self._raise()
    def get_event(self, event_id): self._raise()
    def count(self) -> int: self._raise()
    def latest(self): self._raise()
    def export_events(self) -> list: self._raise()
    def import_events(self, events: list) -> dict: self._raise()
    def create_checkpoint(self) -> dict: self._raise()
    def list_checkpoints(self) -> list: self._raise()
    def close(self): pass
