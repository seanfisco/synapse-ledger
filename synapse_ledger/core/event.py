"""Event model — CONTRACTS.md v1.0, section 2. LedgerEvent, schema_version "1.0"."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LedgerEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: str
    source_id: str
    actor_id: str
    timestamp: datetime = Field(default_factory=utcnow)
    sequence: int
    payload: dict[str, Any] = Field(default_factory=dict)
    previous_hash: str
    event_hash: str
    schema_version: str = "1.0"


class AppendEventRequest(BaseModel):
    """Client-supplied fields for an append. sequence / hashes are server-assigned."""
    event_id: UUID | None = None
    event_type: str
    source_id: str
    actor_id: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime | None = None
