"""Hashing — SHA-256 over canonical bytes. No LLM determines integrity."""
from __future__ import annotations

import hashlib

from .canonical import canonical_bytes


def calculate_event_hash(event) -> str:
    return hashlib.sha256(canonical_bytes(event)).hexdigest()


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merkle_pair_hash(left_hex: str, right_hex: str) -> str:
    return hashlib.sha256(bytes.fromhex(left_hex) + bytes.fromhex(right_hex)).hexdigest()
