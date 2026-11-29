"""Integrity report — a human-readable, evidence-bearing summary of a chain verification."""
from __future__ import annotations

from datetime import datetime, timezone


def integrity_report(events, verification: dict, checkpoints: list | None = None) -> dict:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "schema_version": "1.0",
        "event_count": len(events),
        "first_sequence": events[0].sequence if events else None,
        "last_sequence": events[-1].sequence if events else None,
        "head_hash": events[-1].event_hash if events else None,
        "valid": verification["valid"],
        "verified_events": verification["verified_events"],
        "failed_event": verification.get("failed_event"),
        "reason": verification.get("reason"),
        "checkpoints": checkpoints or [],
    }
