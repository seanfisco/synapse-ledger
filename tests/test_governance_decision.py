"""Integration 1 tests — GOVERNANCE_DECISION events (Synapse side).

Covers: a well-formed governance decision is accepted through the
existing append path and is retrievable by id with its hash and
chain position; malformed governance events are rejected with the
contract §6 error envelope; ordinary events are unaffected.
"""
import hashlib
import json
import os
import sys
import tempfile
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient

from synapse_ledger.api.routes import create_app
from synapse_ledger.storage.sqlite_store import SQLiteStore

KEY = {"X-Api-Key": "synapse-local-only-change-me"}


def _decision_payload(**overrides):
    payload = {
        "decision_id": str(uuid.uuid4()),
        "principal_id": "agent:muse",
        "capability": "ledger:read",
        "resource_scope": ["project:alpha:repo"],
        "decision": "APPROVED",
        "policy_version": "constitution-1.0",
        "evidence_references": ["evidence:test-1"],
        "verification_status": "VERIFIED",
        "proof_reference": None,
        "lease_id": "lease-1",
        "correlation_id": str(uuid.uuid4()),
        "contract_version": "1.0",
        "payload_schema": "governance.decision/1.0",
        "message_id": str(uuid.uuid4()),
    }
    payload.update(overrides)
    return payload


def make_client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.unlink(path)
    store = SQLiteStore(path)
    return TestClient(create_app(store)), store


def _append_governance(client, payload, event_id=None):
    body = {"event_type": "GOVERNANCE_DECISION", "source_id": "sail",
            "actor_id": payload.get("principal_id", "agent:muse"),
            "payload": payload}
    if event_id is not None:
        body["event_id"] = event_id
    return client.post("/api/v1/ledger/events", headers=KEY, json=body)


def test_valid_governance_decision_accepted_and_retrievable():
    client, _ = make_client()
    payload = _decision_payload()
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 200, r.text
    event = r.json()
    assert event["event_id"] == payload["decision_id"]
    assert event["event_type"] == "GOVERNANCE_DECISION"
    assert event["sequence"] == 1
    assert event["previous_hash"] == "0" * 64
    assert event["schema_version"] == "1.0"
    # GET by id returns everything SAIL needs to verify the event as
    # evidence: hash, previous hash, sequence, schema version, payload.
    got = client.get(f"/api/v1/ledger/events/{event['event_id']}", headers=KEY)
    assert got.status_code == 200
    body = got.json()
    assert body["event_hash"] == event["event_hash"]
    assert body["previous_hash"] == event["previous_hash"]
    assert body["sequence"] == event["sequence"]
    assert body["payload"]["decision_id"] == payload["decision_id"]
    assert body["payload"]["decision"] == "APPROVED"
    # The stored hash recomputes from the canonical bytes (contract §2).
    hashed = {k: v for k, v in body.items() if k != "event_hash"}
    canonical = json.dumps(hashed, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, allow_nan=False).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == body["event_hash"]
    assert client.get("/api/v1/ledger/verify", headers=KEY).json()["valid"] is True


def test_governance_decision_missing_field_rejected_with_envelope():
    client, _ = make_client()
    payload = _decision_payload()
    del payload["policy_version"]
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 422, r.text
    body = r.json()
    assert body["kind"] == "ERROR"
    assert body["envelope_version"] == "1.0"
    assert body["contract_version"] == "1.0"
    assert body["error"]["code"] == "VALIDATION_FAILED"
    assert body["error"]["retryable"] is False
    assert "policy_version" in body["error"]["detail"]["problems"][0]["message"]
    # Nothing was appended.
    assert client.get("/api/v1/ledger/health").json()["event_count"] == 0


def test_governance_decision_bad_decision_value_is_evidence_invalid():
    client, _ = make_client()
    payload = _decision_payload(decision="MAYBE")
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "EVIDENCE_INVALID"


def test_governance_decision_client_chain_value_is_evidence_invalid():
    client, _ = make_client()
    payload = _decision_payload(event_hash="0" * 64)
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "EVIDENCE_INVALID"


def test_governance_decision_wrong_contract_version_unsupported():
    client, _ = make_client()
    payload = _decision_payload(contract_version="2.0")
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "VERSION_UNSUPPORTED"


def test_governance_decision_id_must_match_event_id():
    client, _ = make_client()
    payload = _decision_payload()
    r = _append_governance(client, payload, event_id=str(uuid.uuid4()))
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "VALIDATION_FAILED"


def test_duplicate_governance_decision_event_id_is_409():
    client, _ = make_client()
    payload = _decision_payload()
    assert _append_governance(client, payload, event_id=payload["decision_id"]).status_code == 200
    r = _append_governance(client, payload, event_id=payload["decision_id"])
    assert r.status_code == 409
    assert client.get("/api/v1/ledger/health").json()["event_count"] == 1


def test_ordinary_events_unaffected_by_governance_validation():
    client, _ = make_client()
    r = client.post("/api/v1/ledger/events", headers=KEY,
                    json={"event_type": "NOTE", "source_id": "test",
                          "actor_id": "human:sean", "payload": {"text": "hello"}})
    assert r.status_code == 200, r.text
    assert r.json()["sequence"] == 1


def test_health_reports_1_1_0_and_contract():
    client, _ = make_client()
    body = client.get("/api/v1/ledger/health").json()
    assert body["version"] == "1.1.0"
    assert body["contract_version"] == "1.0"
    assert "governance.decision/1.0" in body["payload_schemas"]
    assert "ledger.event/1.0" in body["payload_schemas"]
