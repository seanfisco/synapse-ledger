"""Entry point: uvicorn main:app"""
from synapse_ledger.api.routes import app

__all__ = ["app"]
