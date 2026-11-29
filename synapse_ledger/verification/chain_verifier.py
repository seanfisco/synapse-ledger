"""Chain verifier — full chain, detailed first-failure report.

Adapted to the CONTRACTS.md v1.0 genesis rule: the first event's
previous_hash must be 64 zeroes. A chain is valid only if every
event's hash, predecessor link, and sequence (1-based, contiguous)
all check out. Verification is deterministic and reproducible:
no LLM determines integrity.
"""
from __future__ import annotations

from ..core.genesis import GENESIS_PREVIOUS_HASH
from .event_verifier import verify_event


class LedgerVerifier:
    def verify_event(self, event, expected_previous_hash: str) -> dict:
        return verify_event(event, expected_previous_hash)

    def verify_chain(self, events, genesis_hash: str = GENESIS_PREVIOUS_HASH) -> dict:
        ordered = sorted(events, key=lambda e: e.sequence)
        previous_hash = genesis_hash
        verified = 0
        for event in ordered:
            if event.sequence != verified + 1:
                return {"valid": False, "verified_events": verified,
                        "failed_event": str(event.event_id),
                        "reason": f"SEQUENCE_GAP: expected {verified + 1}, got {event.sequence}"}
            result = verify_event(event, previous_hash)
            if not result["valid"]:
                return {"valid": False, "verified_events": verified,
                        "failed_event": str(event.event_id), "reason": result["reason"]}
            previous_hash = event.event_hash
            verified += 1
        return {"valid": True, "verified_events": verified,
                "failed_event": None, "reason": None}

    def verify_checkpoint(self, events, checkpoint: dict) -> dict:
        """Recompute the Merkle root from the events and compare it to the stored root."""
        from ..storage.sqlite_store import merkle_root
        in_range = [e for e in events
                    if checkpoint["from_sequence"] <= e.sequence <= checkpoint["to_sequence"]]
        if len(in_range) != checkpoint["event_count"]:
            return {"valid": False, "reason": "EVENT_COUNT_MISMATCH",
                    "expected": checkpoint["event_count"], "actual": len(in_range)}
        root = merkle_root([e.event_hash for e in sorted(in_range, key=lambda e: e.sequence)])
        return {"valid": root == checkpoint["merkle_root"],
                "reason": None if root == checkpoint["merkle_root"] else "MERKLE_ROOT_MISMATCH",
                "computed_root": root, "stored_root": checkpoint["merkle_root"]}
