"""Tenant-scoped issuance and replacement of one-time MFA recovery codes.

The caller owns the database transaction and must commit before returning the
plaintext codes to the user. Plaintext is returned once and is never persisted.
"""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.main import MfaCredential, MfaRecoveryCode
from app.mfa_recovery import generate_recovery_codes, hash_recovery_code


def issue_recovery_codes(
    session: Session,
    *,
    organization_id: int,
    user_id: int,
    count: int = 10,
) -> list[str]:
    """Replace a user's recovery codes, requiring an already-enabled MFA credential.

    The enabled credential row is locked to serialize concurrent replacements on
    databases that support SELECT FOR UPDATE. The caller owns commit/rollback.
    """
    credential = session.scalar(
        select(MfaCredential)
        .where(
            MfaCredential.organization_id == organization_id,
            MfaCredential.user_id == user_id,
            MfaCredential.enabled_at.is_not(None),
            MfaCredential.pending_expires_at.is_(None),
            MfaCredential.last_used_counter.is_not(None),
        )
        .with_for_update()
    )
    if credential is None:
        raise ValueError("MFA must be enabled before recovery codes can be issued")

    codes = generate_recovery_codes(count)
    replacements = [
        MfaRecoveryCode(
            organization_id=organization_id,
            user_id=user_id,
            code_hash=hash_recovery_code(code),
        )
        for code in codes
    ]

    session.execute(
        delete(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == organization_id,
            MfaRecoveryCode.user_id == user_id,
        )
    )
    session.add_all(replacements)
    session.flush()
    return codes
