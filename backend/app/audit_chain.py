"""Deterministic hashing helpers for tenant-scoped audit event chains."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

GENESIS_HASH = "0" * 64


def canonical_timestamp(value: datetime) -> str:
    """Normalize timestamps so PostgreSQL and SQLite serialize identically."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def canonical_event_payload(
    *,
    organization_id: int,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str,
    details: dict[str, Any],
    created_at: datetime,
) -> str:
    payload = {
        "organization_id": organization_id,
        "actor_user_id": actor_user_id,
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "details": details,
        "created_at": canonical_timestamp(created_at),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_event_hash(previous_hash: str, canonical_payload: str) -> str:
    if len(previous_hash) != 64:
        raise ValueError("previous_hash must be a SHA-256 hex digest")
    try:
        bytes.fromhex(previous_hash)
    except ValueError as exc:
        raise ValueError("previous_hash must be a SHA-256 hex digest") from exc
    material = previous_hash.encode("ascii") + b"\n" + canonical_payload.encode("utf-8")
    return hashlib.sha256(material).hexdigest()
