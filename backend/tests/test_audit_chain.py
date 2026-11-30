from datetime import datetime, timezone

import pytest

from app.audit_chain import (
    GENESIS_HASH,
    canonical_event_payload,
    compute_event_hash,
)


def event_payload(details=None):
    return canonical_event_payload(
        organization_id=7,
        actor_user_id=11,
        action="asset.created",
        entity_type="asset",
        entity_id="42",
        details=details or {"name": "Server"},
        created_at=datetime(2026, 11, 30, 12, 30, tzinfo=timezone.utc),
    )


def test_canonical_payload_is_stable_and_key_order_independent():
    first = event_payload({"name": "Server", "category": "IT"})
    second = event_payload({"category": "IT", "name": "Server"})
    assert first == second


def test_timestamp_normalization_treats_naive_values_as_utc():
    aware = event_payload()
    naive = canonical_event_payload(
        organization_id=7,
        actor_user_id=11,
        action="asset.created",
        entity_type="asset",
        entity_id="42",
        details={"name": "Server"},
        created_at=datetime(2026, 11, 30, 12, 30),
    )
    assert aware == naive


def test_event_hash_links_to_previous_hash():
    first_payload = event_payload()
    first_hash = compute_event_hash(GENESIS_HASH, first_payload)
    second_hash = compute_event_hash(first_hash, event_payload({"name": "Changed"}))
    assert first_hash != second_hash
    assert len(first_hash) == 64
    assert len(second_hash) == 64


def test_event_hash_rejects_invalid_previous_hash():
    with pytest.raises(ValueError, match="SHA-256"):
        compute_event_hash("not-a-hash", event_payload())
