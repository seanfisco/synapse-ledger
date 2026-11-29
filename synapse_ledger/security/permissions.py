"""Permissions — append requires explicit authorization.

Genesis: a shared API key in the X-Api-Key header (SYNAPSE_API_KEY,
default a local dev key, change before non-local use). SAIL is not
yet built, so there is no SAIL adapter to consult — the adapter
reports UNINTEGRATED and the local key is the only gate. This is a
documented limitation, not a claim of SAIL integration.
"""
from __future__ import annotations

import os

API_KEY = os.environ.get("SYNAPSE_API_KEY", "synapse-local-only-change-me")
SAIL_ADAPTER_STATUS = "UNINTEGRATED"


def check_api_key(provided: str | None) -> bool:
    return provided is not None and provided == API_KEY


def authorize_append(api_key: str | None, actor_id: str) -> dict:
    if not check_api_key(api_key):
        return {"authorized": False, "reason": "UNAUTHORIZED"}
    if not actor_id:
        return {"authorized": False, "reason": "MISSING_ACTOR"}
    return {"authorized": True, "reason": None, "sail_adapter": SAIL_ADAPTER_STATUS}
