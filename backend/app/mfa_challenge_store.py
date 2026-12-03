"""Atomic state transitions for MFA login challenges and recovery codes.

Callers own the transaction. Verification of TOTP/recovery-code material happens
before these helpers; successful consumption is enforced by conditional updates.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import case, or_, update
from sqlalchemy.orm import Session

from app.models import MfaLoginChallenge, MfaRecoveryCode

MAX_CHALLENGE_ATTEMPTS = 10
CHALLENGE_LOCK_SECONDS = 300


def _aware(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be a timezone-aware datetime")


def record_challenge_failure(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    challenge_id: str,
    now: datetime,
) -> bool:
    """Count a failed proof atomically; an expired temporary lock starts a new window."""
    _aware(now, "now")
    lock_expired = MfaLoginChallenge.locked_until.is_not(None) & (
        MfaLoginChallenge.locked_until <= now
    )
    next_attempts = case(
        (lock_expired, 1),
        else_=MfaLoginChallenge.attempts + 1,
    )
    result = session.execute(
        update(MfaLoginChallenge)
        .where(
            MfaLoginChallenge.id == challenge_id,
            MfaLoginChallenge.organization_id == organization_id,
            MfaLoginChallenge.user_id == user_id,
            MfaLoginChallenge.consumed_at.is_(None),
            MfaLoginChallenge.expires_at > now,
            or_(
                MfaLoginChallenge.attempts < MAX_CHALLENGE_ATTEMPTS,
                lock_expired,
            ),
            (
                MfaLoginChallenge.locked_until.is_(None)
                | (MfaLoginChallenge.locked_until <= now)
            ),
        )
        .values(
            attempts=next_attempts,
            locked_until=case(
                (
                    next_attempts >= MAX_CHALLENGE_ATTEMPTS,
                    now + timedelta(seconds=CHALLENGE_LOCK_SECONDS),
                ),
                else_=None,
            ),
        )
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def consume_login_challenge(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    challenge_id: str,
    now: datetime,
) -> bool:
    """Atomically consume a valid challenge after any temporary lock has expired."""
    _aware(now, "now")
    lock_expired = MfaLoginChallenge.locked_until.is_not(None) & (
        MfaLoginChallenge.locked_until <= now
    )
    result = session.execute(
        update(MfaLoginChallenge)
        .where(
            MfaLoginChallenge.id == challenge_id,
            MfaLoginChallenge.organization_id == organization_id,
            MfaLoginChallenge.user_id == user_id,
            MfaLoginChallenge.consumed_at.is_(None),
            MfaLoginChallenge.expires_at > now,
            or_(
                MfaLoginChallenge.attempts < MAX_CHALLENGE_ATTEMPTS,
                lock_expired,
            ),
            (
                MfaLoginChallenge.locked_until.is_(None)
                | (MfaLoginChallenge.locked_until <= now)
            ),
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def consume_recovery_code(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    recovery_code_id: int,
    now: datetime,
) -> bool:
    """Consume a previously verified recovery-code row once, scoped to its tenant."""
    _aware(now, "now")
    result = session.execute(
        update(MfaRecoveryCode)
        .where(
            MfaRecoveryCode.id == recovery_code_id,
            MfaRecoveryCode.organization_id == organization_id,
            MfaRecoveryCode.user_id == user_id,
            MfaRecoveryCode.consumed_at.is_(None),
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1
