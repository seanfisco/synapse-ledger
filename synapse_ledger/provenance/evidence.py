"""Evidence — an evidence reference is the event's own hash plus its
sequence and source. Evidence is never a bare claim: it always names
the event that backs it.
"""
from __future__ import annotations


def evidence_reference(event) -> str:
    return f"synapse-ledger:event:{event.event_id}:seq:{event.sequence}:hash:{event.event_hash}"


def evidence_for(event, source_description: str = "") -> dict:
    return {
        "event_id": str(event.event_id),
        "sequence": event.sequence,
        "source_id": event.source_id,
        "source_description": source_description,
        "event_hash": event.event_hash,
        "previous_hash": event.previous_hash,
        "evidence_reference": evidence_reference(event),
    }
