"""Source registry — who may write, and when each source was first seen."""
from __future__ import annotations

from datetime import datetime, timezone


class SourceRegistry:
    def __init__(self):
        self._sources: dict[str, dict] = {}

    def register(self, source_id: str, description: str = "") -> dict:
        if source_id not in self._sources:
            self._sources[source_id] = {
                "source_id": source_id, "description": description,
                "first_seen_at": datetime.now(timezone.utc).isoformat(),
            }
        return self._sources[source_id]

    def get(self, source_id: str):
        return self._sources.get(source_id)

    def list_sources(self) -> list:
        return list(self._sources.values())
