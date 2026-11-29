"""Canonical serialization — CONTRACTS.md v1.0, section 2.

JSON, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
allow_nan=False, UTF-8. event_hash is EXCLUDED from its own hash
input. All other fields are included. Canonicalization rules are
versioned and must never change silently.
"""
from __future__ import annotations

import json
from datetime import datetime

CANONICAL_VERSION = "1.0"


def _normalise(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _normalise(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalise(v) for v in value]
    return value


def event_to_canonical_dict(event) -> dict:
    """Return the dict that is hashed: everything except event_hash."""
    if hasattr(event, "model_dump"):
        data = event.model_dump(mode="json", exclude={"event_hash"})
    elif isinstance(event, dict):
        data = {k: v for k, v in event.items() if k != "event_hash"}
    else:
        raise TypeError("event must be a LedgerEvent or dict")
    return _normalise(data)


def canonical_bytes(event) -> bytes:
    return json.dumps(
        event_to_canonical_dict(event),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
