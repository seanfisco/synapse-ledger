"""Contract §6 error envelope (Integration Contract v1.0).

All errors raised by NEW integration code paths use this single
envelope. Pre-existing Genesis error paths (plain HTTPException
details) are unchanged, so Genesis behaviour is preserved.
"""
from __future__ import annotations

from fastapi.responses import JSONResponse

CONTRACT_VERSION = "1.0"
ENVELOPE_VERSION = "1.0"


class IntegrationError(Exception):
    """An integration error that must be reported as a §6 envelope.

    code: one of the contract §6 taxonomy codes.
    status: the HTTP status paired with that code.
    retryable: whether the caller may retry (only for retryable codes).
    detail: extra fields; never carries secrets or credentials.
    """

    def __init__(self, code: str, message: str, status: int = 422,
                 retryable: bool = False, detail: dict | None = None,
                 correlation_id: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.retryable = retryable
        self.detail = detail or {}
        self.correlation_id = correlation_id


def error_envelope(code: str, message: str, correlation_id: str | None = None,
                   retryable: bool = False, detail: dict | None = None) -> dict:
    return {
        "envelope_version": ENVELOPE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "kind": "ERROR",
        "error": {
            "code": code,
            "message": message,
            "retryable": retryable,
            "correlation_id": correlation_id,
            "detail": detail or {},
        },
    }


def integration_error_response(exc: IntegrationError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content=error_envelope(exc.code, exc.message, exc.correlation_id,
                               exc.retryable, exc.detail),
    )
