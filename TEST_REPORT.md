# Test Report — Synapse Ledger 1.0.0 Genesis

Date: 2026-11-29. Command:
`cd ~/workspace/your_files/synapse-ledger && .venv/bin/python -m pytest tests/ -q`
Environment: Python 3.12.3, FastAPI 0.165.0, pytest 9.2.0.

## Result

- Tests executed: 19
- Tests passed: 19
- Tests failed: 0
- Tests skipped: 0

The suite was run twice with the same result (19 passed, 0 failed).

## Tests

| Test | File | Result |
|---|---|---|
| test_canonical_serialization_is_deterministic | test_core.py | Passed |
| test_identical_input_identical_hash | test_core.py | Passed |
| test_payload_modification_detection | test_core.py | Passed |
| test_deletion_detection | test_core.py | Passed |
| test_reordering_detection | test_core.py | Passed |
| test_duplicate_prevention | test_core.py | Passed |
| test_concurrent_appends (20 threads) | test_core.py | Passed |
| test_database_recovery (close + reopen) | test_core.py | Passed |
| test_genesis_verification | test_core.py | Passed |
| test_checkpoint_verification | test_core.py | Passed |
| test_signature_verification_and_rotation | test_core.py | Passed |
| test_export_import_integrity (incl. tampered export rejected whole) | test_core.py | Passed |
| test_postgres_store_is_labelled_not_connected | test_core.py | Passed |
| test_replay_verifier_inputs_are_deterministic_and_match | test_core.py | Passed |
| test_health_and_append_flow | test_api.py | Passed |
| test_append_requires_auth | test_api.py | Passed |
| test_list_get_verify_checkpoints_provenance_endpoints | test_api.py | Passed |
| test_duplicate_append_returns_409 | test_api.py | Passed |
| test_correction_is_a_new_event_not_a_rewrite | test_api.py | Passed |

## Server smoke test (separate from pytest)

Uvicorn started on 127.0.0.1:8002 and 8003 (temporary databases
under /tmp, not the project database). Observed:
health 200 with event_count 0 and ledger_valid true; unauthenticated
append 401; authenticated append 200, sequence 1, previous_hash 64
zeroes, schema_version 1.0; GET by event id 200; verify valid=true,
verified_events 1, checkpoint verification valid=true;
checkpoints listed; provenance returned the event, evidence and
signature; list returned 1 event. Servers stopped afterwards.
One smoke-test run had a harness error in its own id-extraction
step (wrong working directory), so get/provenance returned 404 in
that run; the run was repeated correctly and both returned 200.
No test was reported as passing without being executed.

## Integration 1 — Synapse ↔ SAIL (1.1.0), verified 2026-11-29

Suite: **28 passed, 0 failed** (run twice, same result).
- 19 Genesis tests, unchanged.
- 9 new tests (`tests/test_governance_decision.py`): a well-formed
  GOVERNANCE_DECISION event is accepted through the existing append
  path and retrievable by id with hash, previous hash, sequence and
  schema version (hash recomputed with an independent canonical
  implementation); missing field → 422 VALIDATION_FAILED with the
  contract §6 error envelope and nothing appended; bad decision
  value → 422 EVIDENCE_INVALID; client-supplied event_hash → 422
  EVIDENCE_INVALID; contract_version 2.0 → 422
  VERSION_UNSUPPORTED; decision_id not equal to the append event_id
  → 422 VALIDATION_FAILED; duplicate event id → 409 with one event
  stored; ordinary NOTE events unaffected; health reports version
  1.1.0, contract_version 1.0, and both payload schemas.

## Live smoke test — Integration 1 (separate from pytest)

Both services started with temporary databases (Synapse on
127.0.0.1:8000, SAIL on 127.0.0.1:8002, SAIL pointed at Synapse
via SYNAPSE_BASE_URL), then stopped: health 200 on both
(Synapse 1.1.0 / contract 1.0; SAIL 1.1.0 / contract 1.0 /
synapse_adapter INTEGRATED); approval created as agent:muse,
approved as human:sean, lease issued; evaluate → APPROVED with
synapse_recorded=true, synapse_evidence_status VERIFIED; the
Synapse event (GOVERNANCE_DECISION, sequence 1) fetched by id,
hash recomputed and matching, payload decision APPROVED with the
correct lease id; chain verify valid=true, verified_events 1.
No servers left running.
