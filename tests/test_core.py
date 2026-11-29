"""Core ledger tests: canonical serialization, hashing, tamper / deletion /
reordering detection, duplicate prevention, genesis, checkpoints,
signatures, export/import, recovery.
"""
import copy
import json
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from synapse_ledger.core.canonical import canonical_bytes, event_to_canonical_dict
from synapse_ledger.core.event import AppendEventRequest, LedgerEvent
from synapse_ledger.core.genesis import GENESIS_PREVIOUS_HASH
from synapse_ledger.core.hashing import calculate_event_hash
from synapse_ledger.security.signatures import SigningKeyRegistry
from synapse_ledger.storage.database import DuplicateEventError, NotConnectedError
from synapse_ledger.storage.postgres_store import PostgresStore
from synapse_ledger.storage.sqlite_store import SQLiteStore, merkle_root
from synapse_ledger.verification.chain_verifier import LedgerVerifier
from synapse_ledger.verification.replay_verifier import replay_inputs, verify_replay


def make_store():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.unlink(path)
    return SQLiteStore(path)


def append(store, event_type="TEST", source="test", actor="agent:muse", payload=None):
    return store.append(AppendEventRequest(event_type=event_type, source_id=source, actor_id=actor, payload=payload or {"n": 1}))


def test_canonical_serialization_is_deterministic():
    event = LedgerEvent(event_id="00000000-0000-0000-0000-000000000001", event_type="T",
                        source_id="s", actor_id="a", sequence=1, payload={"b": 2, "a": 1},
                        previous_hash=GENESIS_PREVIOUS_HASH, event_hash="x")
    raw = canonical_bytes(event)
    assert raw == json.dumps(event_to_canonical_dict(event), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    # key order in payload must not matter
    event2 = event.model_copy(update={"payload": {"a": 1, "b": 2}})
    assert canonical_bytes(event2) == raw
    assert "event_hash" not in event_to_canonical_dict(event)


def test_identical_input_identical_hash():
    s1, s2 = make_store(), make_store()
    e1 = append(s1, payload={"x": [1, 2, 3]})
    # same timestamp / id / payload in a second store must hash identically
    from synapse_ledger.core.event import AppendEventRequest as Req
    e2 = s2.append(Req(event_id=e1.event_id, event_type=e1.event_type, source_id=e1.source_id,
                       actor_id=e1.actor_id, payload=e1.payload, timestamp=e1.timestamp))
    assert e1.event_hash == e2.event_hash
    assert calculate_event_hash(e1) == e1.event_hash


def test_payload_modification_detection():
    store = make_store()
    append(store); append(store)
    events = store.list_events()
    tampered = copy.deepcopy(events)
    tampered[1].payload = {"n": 999}
    report = LedgerVerifier().verify_chain(tampered)
    assert report["valid"] is False
    assert report["failed_event"] == str(events[1].event_id)
    assert report["reason"] == "HASH_MISMATCH"


def test_deletion_detection():
    store = make_store()
    for _ in range(3):
        append(store)
    events = store.list_events()
    remaining = [events[0], events[2]]  # middle event deleted
    report = LedgerVerifier().verify_chain(remaining)
    assert report["valid"] is False  # sequence gap / predecessor mismatch


def test_reordering_detection():
    store = make_store()
    for _ in range(3):
        append(store)
    events = store.list_events()
    reordered = [events[1], events[0], events[2]]
    # verify_chain sorts by sequence, so a reordered *list* is still valid —
    # what must fail is a reordered chain where sequence/hash links break.
    # Simulate that by swapping sequences:
    swapped = copy.deepcopy(events)
    swapped[0].sequence, swapped[1].sequence = swapped[1].sequence, swapped[0].sequence
    report = LedgerVerifier().verify_chain(swapped)
    assert report["valid"] is False


def test_duplicate_prevention():
    store = make_store()
    first = append(store)
    with pytest.raises(DuplicateEventError):
        store.append(AppendEventRequest(event_id=first.event_id, event_type="T", source_id="s", actor_id="a", payload={}))


def test_concurrent_appends():
    store = make_store()
    errors = []

    def worker(i):
        try:
            append(store, payload={"worker": i})
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    events = store.list_events()
    assert len(events) == 20
    assert [e.sequence for e in events] == list(range(1, 21))
    assert LedgerVerifier().verify_chain(events)["valid"] is True


def test_database_recovery():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd); os.unlink(path)
    store = SQLiteStore(path)
    append(store); append(store)
    store.close()
    # reopen: WAL recovery must restore both events, chain still valid
    reopened = SQLiteStore(path)
    events = reopened.list_events()
    assert len(events) == 2
    assert LedgerVerifier().verify_chain(events)["valid"] is True
    reopened.close()


def test_genesis_verification():
    store = make_store()
    first = append(store)
    assert first.sequence == 1
    assert first.previous_hash == GENESIS_PREVIOUS_HASH
    assert LedgerVerifier().verify_chain(store.list_events())["valid"] is True
    # wrong genesis must fail
    report = LedgerVerifier().verify_chain(store.list_events(), genesis_hash="f" * 64)
    assert report["valid"] is False


def test_checkpoint_verification():
    store = make_store()
    for _ in range(5):
        append(store)
    checkpoint = store.create_checkpoint()
    assert checkpoint["event_count"] == 5
    assert checkpoint["merkle_root"] == merkle_root([e.event_hash for e in store.list_events()])
    result = LedgerVerifier().verify_checkpoint(store.list_events(), checkpoint)
    assert result["valid"] is True
    bad = dict(checkpoint, merkle_root="0" * 64)
    assert LedgerVerifier().verify_checkpoint(store.list_events(), bad)["valid"] is False


def test_signature_verification_and_rotation():
    registry = SigningKeyRegistry(current_key="test-secret")
    sig = registry.sign("abc123")
    assert registry.verify("abc123", sig["key_id"], sig["signature"]) is True
    assert registry.verify("abc123", sig["key_id"], "0" * 64) is False
    assert registry.verify("different", sig["key_id"], sig["signature"]) is False
    registry.rotate("key-2026-02", "new-secret")
    # old signature still verifies (key retained), new key signs differently
    assert registry.verify("abc123", sig["key_id"], sig["signature"]) is True
    assert registry.sign("abc123")["key_id"] == "key-2026-02"
    assert len(registry.metadata()) == 2
    assert "secret" not in json.dumps(registry.metadata())


def test_export_import_integrity():
    store = make_store()
    for _ in range(3):
        append(store)
    exported = store.export_events()
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd); os.unlink(path)
    target = SQLiteStore(path)
    result = target.import_events(exported)
    assert result["imported"] == 3 and result["valid"] is True
    assert [e.event_hash for e in target.list_events()] == [e.event_hash for e in store.list_events()]
    # tampered export must be rejected whole
    tampered = copy.deepcopy(exported)
    tampered[1]["payload"] = {"n": 999}
    fd2, path2 = tempfile.mkstemp(suffix=".db")
    os.close(fd2); os.unlink(path2)
    target2 = SQLiteStore(path2)
    result2 = target2.import_events(tampered)
    assert result2["valid"] is False
    assert target2.count() == 0


def test_postgres_store_is_labelled_not_connected():
    store = PostgresStore()
    assert store.connected is False
    with pytest.raises(NotConnectedError):
        store.append(AppendEventRequest(event_type="T", source_id="s", actor_id="a"))


def test_replay_verifier_inputs_are_deterministic_and_match():
    store = make_store()
    for _ in range(3):
        append(store)
    events = store.list_events()
    assert replay_inputs(events) == replay_inputs(events)
    assert verify_replay(events, events)["valid"] is True
    assert verify_replay(events, events[:2])["valid"] is False
