"""Tenant-scoped audit event recording and hash-chain persistence."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit_chain import GENESIS_HASH, canonical_event_payload, compute_event_hash
from app.models import AuditEvent, Organization, User


def record_security_event(
    session: Session,
    *,
    organization_id: int,
    action: str,
    entity_type: str,
    entity_id: int | str,
    details: dict | None = None,
    actor_user_id: int | None = None,
) -> None:
    """Append a tenant-scoped security event; unauthenticated actors stay null."""
    # Serialize writers per organization so concurrent transactions cannot fork
    # the tenant's hash chain. PostgreSQL enforces the row lock; SQLite serializes
    # the write transaction at flush time.
    session.scalar(
        select(Organization)
        .where(Organization.id == organization_id)
        .with_for_update()
    )
    previous_hash = session.scalar(
        select(AuditEvent.event_hash)
        .where(AuditEvent.organization_id == organization_id)
        .order_by(AuditEvent.id.desc())
        .limit(1)
    ) or GENESIS_HASH
    created_at = datetime.now(timezone.utc)
    safe_details = details or {}
    canonical = canonical_event_payload(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=safe_details,
        created_at=created_at,
    )
    session.add(AuditEvent(
        organization_id=organization_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=safe_details,
        previous_hash=previous_hash,
        event_hash=compute_event_hash(previous_hash, canonical),
        created_at=created_at,
    ))
    session.flush()


def record_audit(
    session: Session,
    user: User,
    action: str,
    entity_type: str,
    entity_id: int | str,
    details: dict | None = None,
) -> None:
    """Record an event performed by an authenticated tenant user."""
    record_security_event(
        session,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
    )

