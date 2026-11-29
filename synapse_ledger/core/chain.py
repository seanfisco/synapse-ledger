"""Chain helpers — predecessor linkage and ordering rules."""
from __future__ import annotations

from .genesis import GENESIS_PREVIOUS_HASH


def expected_previous_hash(events) -> str:
    """Hash the next event must reference: genesis, or the last event's hash."""
    if not events:
        return GENESIS_PREVIOUS_HASH
    return events[-1].event_hash


def check_sequence_contiguity(events) -> tuple[bool, str | None]:
    expected = 1
    for event in events:
        if event.sequence != expected:
            return False, f"expected sequence {expected}, got {event.sequence} at {event.event_id}"
        expected += 1
    return True, None
