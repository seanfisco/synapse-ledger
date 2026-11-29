"""Event verifier — one event, one expected predecessor hash."""
from __future__ import annotations

from ..core.hashing import calculate_event_hash


def verify_event(event, expected_previous_hash: str) -> dict:
    if event.previous_hash != expected_previous_hash:
        return {"valid": False, "reason": "PREVIOUS_HASH_MISMATCH",
                "event_id": str(event.event_id)}
    calculated = calculate_event_hash(event)
    if calculated != event.event_hash:
        return {"valid": False, "reason": "HASH_MISMATCH",
                "event_id": str(event.event_id)}
    return {"valid": True, "event_id": str(event.event_id)}
