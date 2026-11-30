"""Generation and password-hash verification for one-time MFA recovery codes.

Plaintext values are returned only to the caller for one-time display. Persist only
the encoded verifier and discard the plaintext after the enrollment response.
"""
from __future__ import annotations

import re
import secrets

from pwdlib import PasswordHash

_RECOVERY_CODE_BYTES = 16
_DEFAULT_CODE_COUNT = 10
_MAX_CODE_COUNT = 20
_CODE_PATTERN = re.compile(r"^[0-9A-F]{32}$")
_password_hash = PasswordHash.recommended()


def _normalize_recovery_code(code: str) -> str:
    if not isinstance(code, str):
        raise ValueError("Recovery code must be a string")
    normalized = "".join(code.split()).replace("-", "").upper()
    if not _CODE_PATTERN.fullmatch(normalized):
        raise ValueError("Recovery code has an invalid format")
    return normalized


def generate_recovery_codes(count: int = _DEFAULT_CODE_COUNT) -> list[str]:
    """Generate unique 128-bit recovery codes formatted for manual entry."""
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= _MAX_CODE_COUNT:
        raise ValueError("Recovery-code count must be between 1 and 20")
    codes: set[str] = set()
    while len(codes) < count:
        raw = secrets.token_hex(_RECOVERY_CODE_BYTES).upper()
        codes.add("-".join(raw[index : index + 4] for index in range(0, len(raw), 4)))
    return sorted(codes)


def hash_recovery_code(code: str) -> str:
    """Return a pwdlib recommended password hash; never persist the plaintext code."""
    normalized = _normalize_recovery_code(code)
    return _password_hash.hash(normalized)


def verify_recovery_code(code: str, encoded_hash: str) -> bool:
    """Verify a presented code against its stored hash, failing closed on bad input."""
    try:
        normalized = _normalize_recovery_code(code)
        if not isinstance(encoded_hash, str) or not encoded_hash:
            return False
        return _password_hash.verify(normalized, encoded_hash)
    except Exception:
        # Corrupt or unsupported stored hashes must not authenticate a user.
        return False
