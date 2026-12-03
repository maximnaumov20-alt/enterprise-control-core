"""Verify and atomically consume tenant-scoped MFA recovery codes."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MfaRecoveryCode
from app.mfa_challenge_store import consume_recovery_code
from app.mfa_recovery import verify_recovery_code


def verify_and_consume_recovery_code(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    presented_code: str,
    now: datetime,
) -> bool:
    """Verify one code and atomically consume its row; caller owns commit/rollback.

    All unconsumed hashes for the tenant/user are checked before deciding, avoiding
    an early-exit signal about which stored code matched. Ambiguous multiple matches
    fail closed. The conditional UPDATE in consume_recovery_code prevents replay
    when concurrent requests verify the same code.
    """
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")

    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == organization_id,
            MfaRecoveryCode.user_id == user_id,
            MfaRecoveryCode.consumed_at.is_(None),
        )
    ).all()

    matched_ids: list[int] = []
    for row in rows:
        if verify_recovery_code(presented_code, row.code_hash):
            matched_ids.append(row.id)

    if len(matched_ids) != 1:
        return False

    return consume_recovery_code(
        session,
        organization_id=organization_id,
        user_id=user_id,
        recovery_code_id=matched_ids[0],
        now=now,
    )
