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
