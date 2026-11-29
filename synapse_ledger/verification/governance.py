"""GOVERNANCE_DECISION event validation — Integration 1 (v1.1.0).

A GOVERNANCE_DECISION event is how SAIL records a governance
decision in Synapse (Integration Contract §5, §8; payload schema
"governance.decision/1.0"). The payload must carry the full decision
record so any verifier can check it against SAIL without asking
SAIL. The ledger assigns sequence, previous_hash and event_hash;
a client that tries to dictate any of those is rejected with
EVIDENCE_INVALID.

Validation failures are reported as contract §6 errors:
  VALIDATION_FAILED (422) — missing field, wrong type, or a field
      that does not match its declared shape.
  EVIDENCE_INVALID (422) — a client-supplied chain value, or a
      decision/verification_status outside its enum.
  VERSION_UNSUPPORTED (422) — contract_version or payload_schema the
      ledger does not accept.

This module is deterministic and contains no network, no LLM, and
no execution authority.
"""
from __future__ import annotations

import uuid

DECISION_VALUES = {"APPROVED", "DENIED", "HOLD", "ESCALATED", "REVOKED", "EXPIRED"}
VERIFICATION_STATUSES = {"VERIFIED", "INVALID", "UNKNOWN"}
CONTRACT_VERSION = "1.0"
PAYLOAD_SCHEMA = "governance.decision/1.0"

# field -> expected type description
_REQUIRED_STRINGS = ("decision_id", "principal_id", "capability",
                     "policy_version", "correlation_id")
_REQUIRED_LISTS = ("resource_scope", "evidence_references")
_OPTIONAL_STRINGS = ("lease_id", "proof_reference")


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


def validate_governance_decision(payload: dict, event_id: str | None = None) -> list[dict]:
    """Return a list of problems; each is {"code", "message"}.

    An empty list means the payload is a well-formed
    governance.decision/1.0 record. ``event_id`` is the event_id from
    the append request; when present it must equal payload decision_id
    (the idempotency key and the decision are the same id).
    """
    problems: list[dict] = []

    def fail(code: str, message: str) -> None:
        problems.append({"code": code, "message": message})

    if not isinstance(payload, dict):
        fail("VALIDATION_FAILED", "GOVERNANCE_DECISION payload must be an object")
        return problems

    # Chain values are server-assigned. A client that supplies them is
    # attempting to dictate evidence, which is rejected as invalid.
    for forbidden in ("event_hash", "previous_hash", "sequence"):
        if forbidden in payload:
            fail("EVIDENCE_INVALID",
                 f"payload must not contain server-assigned field '{forbidden}'")

    for field in _REQUIRED_STRINGS:
        value = payload.get(field)
        if not isinstance(value, str) or not value:
            fail("VALIDATION_FAILED",
                 f"field '{field}' is required and must be a non-empty string")
    for field in _REQUIRED_LISTS:
        value = payload.get(field)
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            fail("VALIDATION_FAILED",
                 f"field '{field}' is required and must be a list of strings")
    for field in _OPTIONAL_STRINGS:
        value = payload.get(field)
        if value is not None and not isinstance(value, str):
            fail("VALIDATION_FAILED",
                 f"field '{field}' must be a string or null")

    decision = payload.get("decision")
    if isinstance(decision, str) and decision not in DECISION_VALUES:
        fail("EVIDENCE_INVALID",
             f"field 'decision' must be one of {sorted(DECISION_VALUES)}")
    verification_status = payload.get("verification_status")
    if isinstance(verification_status, str) and verification_status not in VERIFICATION_STATUSES:
        fail("EVIDENCE_INVALID",
             "field 'verification_status' must be VERIFIED, INVALID or UNKNOWN")
    if isinstance(payload.get("decision_id"), str) and not _is_uuid(payload["decision_id"]):
        fail("VALIDATION_FAILED", "field 'decision_id' must be a UUID string")
    if isinstance(payload.get("correlation_id"), str) and not _is_uuid(payload["correlation_id"]):
        fail("VALIDATION_FAILED", "field 'correlation_id' must be a UUID string")

    if "contract_version" not in payload:
        fail("VALIDATION_FAILED", "field 'contract_version' is required")
    elif payload["contract_version"] != CONTRACT_VERSION:
        fail("VERSION_UNSUPPORTED",
             f"contract_version '{payload.get('contract_version')}' is not supported; "
             f"expected '{CONTRACT_VERSION}'")
    if "payload_schema" not in payload:
        fail("VALIDATION_FAILED", "field 'payload_schema' is required")
    elif payload["payload_schema"] != PAYLOAD_SCHEMA:
        fail("VERSION_UNSUPPORTED",
             f"payload_schema '{payload.get('payload_schema')}' is not supported; "
             f"expected '{PAYLOAD_SCHEMA}'")

    if event_id is not None and isinstance(payload.get("decision_id"), str):
        if str(event_id) != payload["decision_id"]:
            fail("VALIDATION_FAILED",
                 "payload decision_id must equal the append event_id "
                 "(the idempotency key)")

    return problems
