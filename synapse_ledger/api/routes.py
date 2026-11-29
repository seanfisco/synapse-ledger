"""FastAPI routes for Synapse Ledger 1.1.0 (Integration 1).

Append requires an API key. Reads require an API key except /health.
No endpoint deletes or rewrites an event. Corrections are new events.
GOVERNANCE_DECISION events (SAIL decisions, payload schema
"governance.decision/1.0") are validated on append and rejected with
a contract §6 error envelope when malformed.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException

from ..core.event import AppendEventRequest, LedgerEvent
from ..provenance.evidence import evidence_for
from ..provenance.lineage import lineage_for
from ..security.permissions import API_KEY, authorize_append, check_api_key
from ..security.signatures import SigningKeyRegistry
from ..storage.database import DuplicateEventError, SequenceCollisionError
from ..storage.sqlite_store import SQLiteStore
from ..verification.chain_verifier import LedgerVerifier
from ..verification.governance import validate_governance_decision
from ..verification.integrity_report import integrity_report
from .errors import IntegrationError, integration_error_response

SERVICE_VERSION = "1.1.0"
CONTRACT_VERSION = "1.0"
PAYLOAD_SCHEMAS = ["ledger.event/1.0", "governance.decision/1.0"]

DEFAULT_DB = Path(__file__).resolve().parent.parent.parent / "data" / "synapse.db"
signing = SigningKeyRegistry()
verifier = LedgerVerifier()


def get_store() -> SQLiteStore:
    path = os.environ.get("SYNAPSE_DB_PATH", str(DEFAULT_DB))
    return SQLiteStore(path)


def create_app(store: SQLiteStore | None = None) -> FastAPI:
    app = FastAPI(title="Synapse Ledger", version=SERVICE_VERSION,
                  description="Append-only, cryptographically verifiable event ledger — 1.1.0 (Integration 1: SAIL governance decisions recorded)")
    _store = store or get_store()
    app.state.store = _store

    @app.exception_handler(IntegrationError)
    async def integration_error_handler(request, exc: IntegrationError):
        return integration_error_response(exc)

    async def require_key(x_api_key: Optional[str] = Header(default=None)):
        if not check_api_key(x_api_key):
            raise HTTPException(status_code=401, detail="UNAUTHORIZED")

    @app.get("/api/v1/ledger/health")
    async def health():
        events = _store.list_events(limit=10_000)
        verification = verifier.verify_chain(events)
        latest = _store.latest()
        return {"service": "synapse-ledger", "version": SERVICE_VERSION,
                "contract_version": CONTRACT_VERSION,
                "payload_schemas": PAYLOAD_SCHEMAS,
                "schema_version": "1.0", "mode": "APPEND_ONLY",
                "storage": "sqlite-wal", "postgres": "NOT_CONNECTED",
                "event_count": len(events),
                "head_hash": latest.event_hash if latest else None,
                "ledger_valid": verification["valid"],
                "verified_events": verification["verified_events"]}

    @app.post("/api/v1/ledger/events", dependencies=[Depends(require_key)])
    async def append_event(body: AppendEventRequest, x_api_key: Optional[str] = Header(default=None)):
        auth = authorize_append(x_api_key, body.actor_id)
        if not auth["authorized"]:
            raise HTTPException(status_code=401, detail=auth["reason"])
        if body.event_type == "GOVERNANCE_DECISION":
            problems = validate_governance_decision(
                body.payload, event_id=str(body.event_id) if body.event_id else None)
            if problems:
                first = problems[0]
                raise IntegrationError(
                    first["code"], first["message"], status=422,
                    detail={"problems": problems,
                            "payload_schema": "governance.decision/1.0"})
        try:
            event = _store.append(body)
        except DuplicateEventError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except SequenceCollisionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        sig = signing.sign(event.event_hash)
        _store.store_signature(event.event_id, sig["key_id"], sig["algorithm"], sig["signature"])
        _store.create_checkpoint()
        return event

    @app.get("/api/v1/ledger/events", dependencies=[Depends(require_key)])
    async def list_events(limit: int = 100, offset: int = 0,
                          source_id: Optional[str] = None, event_type: Optional[str] = None):
        return _store.list_events(limit=limit, offset=offset, source_id=source_id, event_type=event_type)

    @app.get("/api/v1/ledger/events/{event_id}", dependencies=[Depends(require_key)])
    async def get_event(event_id: str):
        event = _store.get_event(event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="EVENT_NOT_FOUND")
        return event

    @app.get("/api/v1/ledger/verify", dependencies=[Depends(require_key)])
    async def verify():
        events = _store.list_events(limit=10_000)
        verification = verifier.verify_chain(events)
        checkpoints = _store.list_checkpoints()
        checkpoint_checks = [verifier.verify_checkpoint(events, c) for c in checkpoints]
        return {**integrity_report(events, verification, checkpoints),
                "checkpoint_verifications": checkpoint_checks}

    @app.get("/api/v1/ledger/checkpoints", dependencies=[Depends(require_key)])
    async def checkpoints():
        return _store.list_checkpoints()

    @app.get("/api/v1/ledger/provenance/{event_id}", dependencies=[Depends(require_key)])
    async def provenance(event_id: str):
        event = _store.get_event(event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="EVENT_NOT_FOUND")
        events = _store.list_events(limit=10_000)
        lineage = lineage_for(events, event_id)
        sig = _store.get_signature(event_id)
        return {"event": event, "evidence": evidence_for(event),
                "lineage_event_ids": [str(e.event_id) for e in lineage],
                "lineage_length": len(lineage),
                "signature": sig}

    @app.get("/")
    async def root():
        return {"service": "synapse-ledger", "version": SERVICE_VERSION,
                "contract_version": CONTRACT_VERSION,
                "health": "/api/v1/ledger/health"}

    return app


app = create_app()
