"""Lineage — the chain of predecessors for one event, back to genesis."""
from __future__ import annotations


def lineage_for(events, event_id) -> list:
    """All events up to and including event_id, in sequence order."""
    ordered = sorted(events, key=lambda e: e.sequence)
    out = []
    for event in ordered:
        out.append(event)
        if str(event.event_id) == str(event_id):
            return out
    return []


def ancestors_of(events, event_id) -> list:
    chain = lineage_for(events, event_id)
    return chain[:-1] if chain else []
