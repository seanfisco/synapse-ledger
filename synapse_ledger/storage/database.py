"""Store interface — SQLite is the active store in Genesis; PostgreSQL
is the documented, PostgreSQL-compatible target (see postgres_store.py).
Both stores expose the same append / read / verify surface so a
future Postgres store is a drop-in replacement, not a redesign.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class DuplicateEventError(ValueError):
    pass


class SequenceCollisionError(ValueError):
    pass


class NotConnectedError(RuntimeError):
    pass


class LedgerStore(ABC):
    @abstractmethod
    def append(self, request): ...

    @abstractmethod
    def list_events(self, limit=100, offset=0, source_id=None, event_type=None): ...

    @abstractmethod
    def get_event(self, event_id): ...

    @abstractmethod
    def count(self) -> int: ...

    @abstractmethod
    def latest(self): ...

    @abstractmethod
    def export_events(self) -> list: ...

    @abstractmethod
    def import_events(self, events: list) -> dict: ...

    @abstractmethod
    def create_checkpoint(self) -> dict: ...

    @abstractmethod
    def list_checkpoints(self) -> list: ...

    @abstractmethod
    def close(self): ...
