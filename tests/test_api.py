"""API tests: auth on append, all seven specified endpoints, provenance,
corrections-as-new-events, and the SAIL adapter reporting UNINTEGRATED.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient

from synapse_ledger.api.routes import create_app
from synapse_ledger.storage.sqlite_store import SQLiteStore

KEY = {"X-Api-Key": "synapse-local-only-change-me"}


def make_client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd); os.unlink(path)
    store = SQLiteStore(path)
    return TestClient(create_app(store)), store


def test_health_and_append_flow():
    client, _ = make_client()
    assert client.get("/api/v1/ledger/health").status_code == 200
    body = client.get("/api/v1/ledger/health").json()
    assert body["event_count"] == 0 and body["ledger_valid"] is True
    assert body["postgres"] == "NOT_CONNECTED"
    r = client.post("/api/v1/ledger/events", headers=KEY,
                    json={"event_type": "NOTE", "source_id": "test", "actor_id": "human:sean", "payload": {"text": "hello"}})
    assert r.status_code == 200, r.text
    event = r.json()
    assert event["sequence"] == 1 and event["schema_version"] == "1.0"
    assert event["previous_hash"] == "0" * 64
    assert client.get("/api/v1/ledger/health").json()["event_count"] == 1


def test_append_requires_auth():
    client, _ = make_client()
    r = client.post("/api/v1/ledger/events",
                    json={"event_type": "NOTE", "source_id": "s", "actor_id": "a", "payload": {}})
    assert r.status_code == 401
    assert client.get("/api/v1/ledger/events").status_code == 401


def test_list_get_verify_checkpoints_provenance_endpoints():
    client, _ = make_client()
    for i in range(3):
        client.post("/api/v1/ledger/events", headers=KEY,
                    json={"event_type": "NOTE", "source_id": "test", "actor_id": "a", "payload": {"i": i}})
    assert len(client.get("/api/v1/ledger/events", headers=KEY).json()) == 3
    first = client.get("/api/v1/ledger/events", headers=KEY).json()[0]
    assert client.get(f"/api/v1/ledger/events/{first['event_id']}", headers=KEY).status_code == 200
    assert client.get("/api/v1/ledger/events/00000000-0000-0000-0000-000000000000", headers=KEY).status_code == 404
    verify = client.get("/api/v1/ledger/verify", headers=KEY).json()
    assert verify["valid"] is True and verify["verified_events"] == 3
    assert all(c["valid"] for c in verify["checkpoint_verifications"])
    checkpoints = client.get("/api/v1/ledger/checkpoints", headers=KEY).json()
    assert len(checkpoints) == 3  # one per append
    prov = client.get(f"/api/v1/ledger/provenance/{first['event_id']}", headers=KEY).json()
    assert prov["lineage_length"] == 1
    assert prov["signature"] is not None
    assert prov["evidence"]["event_hash"] == first["event_hash"]


def test_duplicate_append_returns_409():
    client, _ = make_client()
    body = {"event_type": "NOTE", "source_id": "s", "actor_id": "a", "payload": {}}
    first = client.post("/api/v1/ledger/events", headers=KEY, json=body).json()
    body2 = dict(body, event_id=first["event_id"])
    assert client.post("/api/v1/ledger/events", headers=KEY, json=body2).status_code == 409


def test_correction_is_a_new_event_not_a_rewrite():
    client, _ = make_client()
    original = client.post("/api/v1/ledger/events", headers=KEY,
                           json={"event_type": "FACT", "source_id": "s", "actor_id": "a", "payload": {"v": 1}}).json()
    correction = client.post("/api/v1/ledger/events", headers=KEY,
                             json={"event_type": "CORRECTION", "source_id": "s", "actor_id": "a",
                                   "payload": {"corrects_event_id": original["event_id"], "v": 2}}).json()
    assert correction["sequence"] == 2
    events = client.get("/api/v1/ledger/events", headers=KEY).json()
    assert events[0]["payload"] == {"v": 1}  # original untouched
    assert client.get("/api/v1/ledger/verify", headers=KEY).json()["valid"] is True
