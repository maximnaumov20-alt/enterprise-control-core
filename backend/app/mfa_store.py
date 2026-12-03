"""Atomic persistence operations for TOTP enrollment and replay prevention.

The caller owns the SQLAlchemy transaction and must commit only after the
surrounding authentication operation has completed successfully.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import MfaCredential
from app.mfa import MAX_COUNTER


def _validate_counter(counter: int) -> None:
    if (
        isinstance(counter, bool)
        or not isinstance(counter, int)
        or not 0 <= counter <= MAX_COUNTER
    ):
        raise ValueError("TOTP counter must be a non-negative supported integer")


def _validate_aware_datetime(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")


def confirm_pending_credential(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    matched_counter: int,
    now: datetime,
) -> bool:
    """Atomically activate an unexpired pending factor and consume its first counter."""
    _validate_counter(matched_counter)
    _validate_aware_datetime(now, "now")

    result = session.execute(
        update(MfaCredential)
        .where(
            MfaCredential.organization_id == organization_id,
            MfaCredential.user_id == user_id,
            MfaCredential.enabled_at.is_(None),
            MfaCredential.pending_expires_at > now,
            MfaCredential.last_used_counter.is_(None),
        )
        .values(
            enabled_at=now,
            pending_expires_at=None,
            last_used_counter=matched_counter,
            updated_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def consume_totp_counter(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    matched_counter: int,
    now: datetime,
) -> bool:
    """Consume a strictly newer TOTP counter using one conditional database update."""
    _validate_counter(matched_counter)
    _validate_aware_datetime(now, "now")

    result = session.execute(
        update(MfaCredential)
        .where(
            MfaCredential.organization_id == organization_id,
            MfaCredential.user_id == user_id,
            MfaCredential.enabled_at.is_not(None),
            MfaCredential.pending_expires_at.is_(None),
            MfaCredential.last_used_counter < matched_counter,
        )
        .values(
            last_used_counter=matched_counter,
            updated_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1
