"""Replay verifier — deterministic replay inputs.

A replay is the ordered list of events themselves. This module checks
that a proposed replay input is complete (contiguous sequence from 1),
in order, and hashes to the same chain as the stored ledger. It never
executes anything and never modifies state.
"""
from __future__ import annotations

from .chain_verifier import LedgerVerifier


def replay_inputs(events) -> list[dict]:
    """Deterministic replay input: events in sequence order, as canonical dicts."""
    from ..core.canonical import event_to_canonical_dict
    return [event_to_canonical_dict(e) for e in sorted(events, key=lambda e: e.sequence)]


def verify_replay(events, replayed_events) -> dict:
    """Re-verify a replayed event list against the stored chain."""
    verifier = LedgerVerifier()
    stored = verifier.verify_chain(events)
    replayed = verifier.verify_chain(replayed_events)
    if not stored["valid"]:
        return {"valid": False, "reason": "STORED_CHAIN_INVALID", "stored": stored}
    if not replayed["valid"]:
        return {"valid": False, "reason": "REPLAY_CHAIN_INVALID", "replayed": replayed}
    same = [e.event_hash for e in sorted(events, key=lambda e: e.sequence)] == \
           [e.event_hash for e in sorted(replayed_events, key=lambda e: e.sequence)]
    return {"valid": same, "reason": None if same else "REPLAY_DIVERGED",
            "event_count": len(events)}
