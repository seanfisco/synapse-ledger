"""Permissions — append requires explicit authorization.

Genesis: a shared API key in the X-Api-Key header (SYNAPSE_API_KEY,
default a local dev key, change before non-local use).

Integration 1 (v1.1.0): SAIL records its governance decisions here
over HTTP with this same key. Synapse does NOT consult SAIL before
accepting an append — the key is the only gate, and actor identity
remains a recorded claim, not a verified identity. Enforcing SAIL
authorization at append time is future work, recorded in
KNOWN_LIMITATIONS.md. The adapter status below therefore reports
NOT_CONSULTED, never a claim that SAIL authorized the append.
"""
from __future__ import annotations

import os

API_KEY = os.environ.get("SYNAPSE_API_KEY", "synapse-local-only-change-me")
SAIL_ADAPTER_STATUS = "NOT_CONSULTED"


def check_api_key(provided: str | None) -> bool:
    return provided is not None and provided == API_KEY


def authorize_append(api_key: str | None, actor_id: str) -> dict:
    if not check_api_key(api_key):
        return {"authorized": False, "reason": "UNAUTHORIZED"}
    if not actor_id:
        return {"authorized": False, "reason": "MISSING_ACTOR"}
    return {"authorized": True, "reason": None, "sail_adapter": SAIL_ADAPTER_STATUS}
