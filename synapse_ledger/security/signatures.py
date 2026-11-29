"""Signatures — HMAC-SHA-256 over the event hash, stdlib only.

Hash integrity is NOT proof of actor identity: a signature binds an
event_hash to a key_id. Key rotation metadata is retained so old
signatures remain verifiable after rotation. The signing key comes
from SYNAPSE_SIGNING_KEY; the default is a local dev key and must be
changed before any non-local use.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone

ALGORITHM = "HMAC-SHA256"


class SigningKeyRegistry:
    def __init__(self, current_key: str | None = None):
        self._keys: dict[str, dict] = {}
        self.current_key_id = "key-2026-01"
        self._keys[self.current_key_id] = {
            "key_id": self.current_key_id,
            "secret": current_key or os.environ.get("SYNAPSE_SIGNING_KEY", "synapse-local-dev-key-change-me"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "retired_at": None, "status": "ACTIVE",
        }

    def rotate(self, new_key_id: str, new_secret: str) -> dict:
        self._keys[self.current_key_id]["status"] = "RETIRED"
        self._keys[self.current_key_id]["retired_at"] = datetime.now(timezone.utc).isoformat()
        self._keys[new_key_id] = {
            "key_id": new_key_id, "secret": new_secret,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "retired_at": None, "status": "ACTIVE",
        }
        self.current_key_id = new_key_id
        return self._keys[new_key_id]

    def sign(self, event_hash: str, key_id: str | None = None) -> dict:
        kid = key_id or self.current_key_id
        entry = self._keys.get(kid)
        if entry is None:
            raise ValueError(f"unknown key_id {kid}")
        sig = hmac.new(entry["secret"].encode(), event_hash.encode(), hashlib.sha256).hexdigest()
        return {"key_id": kid, "algorithm": ALGORITHM, "signature": sig}

    def verify(self, event_hash: str, key_id: str, signature: str) -> bool:
        entry = self._keys.get(key_id)
        if entry is None:
            return False
        expected = hmac.new(entry["secret"].encode(), event_hash.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    def metadata(self) -> list:
        return [{k: v for k, v in entry.items() if k != "secret"}
                for entry in self._keys.values()]
