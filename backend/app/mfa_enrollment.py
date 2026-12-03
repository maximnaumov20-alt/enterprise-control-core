"""Authenticated MFA enrollment, disablement, and recovery-code management."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit_service import record_audit
from app.passwords import password_hash
from app.models import AuthSession, MfaCredential, MfaRecoveryCode, User
from app.mfa import generate_totp_secret, provisioning_uri, verify_totp
from app.mfa_challenge_store import consume_recovery_code
from app.mfa_crypto import MFAEncryptionKeyring, decrypt_totp_secret, encrypt_totp_secret
from app.mfa_rate_limiter import AccountMfaRateLimiter, RateLimitBackendUnavailable
from app.mfa_recovery_store import issue_recovery_codes
from app.mfa_recovery_verify import verify_and_consume_recovery_code
from app.mfa_store import confirm_pending_credential, consume_totp_counter

ENROLLMENT_TTL_SECONDS = 600
RECOVERY_CODE_COUNT = 10
MFA_ISSUER = "Enterprise Control Center"


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _require_rate_limit(
    user: User,
    rate_limiter: AccountMfaRateLimiter,
) -> None:
    try:
        retry_after = rate_limiter.retry_after(user.organization_id, user.id)
    except RateLimitBackendUnavailable as exc:
        raise HTTPException(
            status_code=503, detail="Authentication temporarily unavailable"
        ) from exc
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many MFA attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )


def _record_failed_proof(
    session: Session,
    user: User,
    rate_limiter: AccountMfaRateLimiter,
    *,
    action: str,
    entity_id: str,
    audit_recorder: Callable,
) -> None:
    try:
        rate_limiter.record_failure(user.organization_id, user.id)
        audit_recorder(session, user, action, "mfa_credential", entity_id)
        session.commit()
    except RateLimitBackendUnavailable as exc:
        session.rollback()
        raise HTTPException(
            status_code=503, detail="Authentication temporarily unavailable"
        ) from exc
    except Exception:
        session.rollback()
        raise


def _keyring() -> MFAEncryptionKeyring:
    try:
        return MFAEncryptionKeyring.from_environment()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA encryption is not configured") from exc


def start_enrollment(
    session: Session,
    *,
    user: User,
    current_password: str,
    now: datetime,
    rate_limiter: AccountMfaRateLimiter,
    audit_recorder: Callable = record_audit,
) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    _require_rate_limit(user, rate_limiter)
    if not password_hash.verify(current_password, user.password_hash):
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.enrollment_authentication_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    credential = session.get(MfaCredential, (user.organization_id, user.id))
    now = _utc(now)
    if credential is not None and credential.enabled_at is not None:
        raise HTTPException(status_code=409, detail="MFA is already enabled")

    keyring = _keyring()
    pending_expiry = _utc(credential.pending_expires_at) if (
        credential is not None and credential.pending_expires_at is not None
    ) else None
    if credential is not None and pending_expiry is not None and pending_expiry > now:
        try:
            secret = decrypt_totp_secret(
                credential.encrypted_secret,
                organization_id=user.organization_id,
                user_id=user.id,
                keyring=keyring,
            )
        except Exception as exc:
            raise HTTPException(status_code=503, detail="MFA enrollment is unavailable") from exc
        expires_at = pending_expiry
    else:
        secret = generate_totp_secret()
        encrypted = encrypt_totp_secret(
            secret,
            organization_id=user.organization_id,
            user_id=user.id,
            keyring=keyring,
        )
        expires_at = now + timedelta(seconds=ENROLLMENT_TTL_SECONDS)
        if credential is None:
            credential = MfaCredential(
                organization_id=user.organization_id,
                user_id=user.id,
                encrypted_secret=encrypted,
                enabled_at=None,
                pending_expires_at=expires_at,
                last_used_counter=None,
                created_at=now,
                updated_at=now,
            )
            session.add(credential)
        else:
            credential.encrypted_secret = encrypted
            credential.enabled_at = None
            credential.pending_expires_at = expires_at
            credential.last_used_counter = None
            credential.updated_at = now

    audit_recorder(session, user, "mfa.enrollment_started", "mfa_credential", user.id)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="MFA enrollment state changed") from exc

    return {
        "status": "pending",
        "secret": secret,
        "provisioning_uri": provisioning_uri(secret, user.email, MFA_ISSUER),
        "expires_at": expires_at,
    }


def confirm_enrollment(
    session: Session,
    *,
    user: User,
    code: str,
    now: datetime,
    rate_limiter: AccountMfaRateLimiter,
    audit_recorder: Callable = record_audit,
) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    _require_rate_limit(user, rate_limiter)
    now = _utc(now)
    credential = session.get(MfaCredential, (user.organization_id, user.id))
    if (
        credential is None
        or credential.enabled_at is not None
        or credential.pending_expires_at is None
        or _utc(credential.pending_expires_at) <= now
    ):
        raise HTTPException(status_code=409, detail="No active MFA enrollment to confirm")

    try:
        secret = decrypt_totp_secret(
            credential.encrypted_secret,
            organization_id=user.organization_id,
            user_id=user.id,
            keyring=_keyring(),
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA verification is unavailable") from exc

    matched_counter = verify_totp(secret, code, now.timestamp(), valid_window=1)
    if matched_counter is None or not confirm_pending_credential(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        matched_counter=matched_counter,
        now=now,
    ):
        session.rollback()
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.enrollment_confirmation_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Invalid authenticator code or expired enrollment")

    # The atomic UPDATE intentionally bypasses ORM synchronization. Expire the
    # loaded row so subsequent status reads observe the committed enabled state.
    session.expire(credential)
    try:
        recovery_codes = issue_recovery_codes(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            count=RECOVERY_CODE_COUNT,
        )
        user.token_version += 1
        revoked = session.execute(
            update(AuthSession)
            .where(
                AuthSession.organization_id == user.organization_id,
                AuthSession.user_id == user.id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        audit_recorder(session, user, "mfa.enabled", "mfa_credential", user.id)
        audit_recorder(
            session,
            user,
            "mfa.sessions_revoked_on_enable",
            "mfa_credential",
            user.id,
            {"revoked_sessions": max(revoked.rowcount or 0, 0)},
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="MFA enrollment could not be completed") from exc

    return {
        "status": "enabled",
        "recovery_codes": recovery_codes,
        "sessions_revoked": True,
    }


def get_mfa_status(session: Session, *, user: User) -> dict:
    credential = session.get(MfaCredential, (user.organization_id, user.id))
    remaining = session.scalar(
        select(func.count(MfaRecoveryCode.id)).where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
            MfaRecoveryCode.consumed_at.is_(None),
        )
    ) or 0
    enabled = (
        credential is not None
        and credential.enabled_at is not None
        and credential.pending_expires_at is None
        and credential.last_used_counter is not None
    )
    pending = (
        credential is not None
        and credential.enabled_at is None
        and credential.pending_expires_at is not None
        and _utc(credential.pending_expires_at) > datetime.now(timezone.utc)
    )
    return {
        "status": "enabled" if enabled else "pending" if pending else "disabled",
        "enabled": enabled,
        "recovery_codes_remaining": int(remaining) if enabled else 0,
    }


def disable_mfa(
    session: Session,
    *,
    user: User,
    current_password: str,
    code: str,
    now: datetime,
    rate_limiter: AccountMfaRateLimiter,
    audit_recorder: Callable = record_audit,
) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    _require_rate_limit(user, rate_limiter)
    if not password_hash.verify(current_password, user.password_hash):
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.disable_authentication_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    credential = session.get(MfaCredential, (user.organization_id, user.id))
    if credential is None or credential.enabled_at is None or credential.pending_expires_at is not None:
        raise HTTPException(status_code=409, detail="MFA is not enabled")
    now = _utc(now)
    try:
        secret = decrypt_totp_secret(
            credential.encrypted_secret,
            organization_id=user.organization_id,
            user_id=user.id,
            keyring=_keyring(),
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA verification is unavailable") from exc

    matched_counter = verify_totp(secret, code, now.timestamp(), valid_window=1)
    accepted = False
    if matched_counter is not None:
        accepted = consume_totp_counter(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            matched_counter=matched_counter,
            now=now,
        )
    if not accepted:
        accepted = verify_and_consume_recovery_code(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            presented_code=code,
            now=now,
        )
    if not accepted:
        session.rollback()
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.disable_proof_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Invalid authenticator or recovery code")

    session.delete(credential)
    session.execute(
        update(MfaRecoveryCode)
        .where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
        )
        .values(consumed_at=now)
    )
    user.token_version += 1
    revoked = session.execute(
        update(AuthSession)
        .where(
            AuthSession.organization_id == user.organization_id,
            AuthSession.user_id == user.id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    audit_recorder(session, user, "mfa.disabled", "mfa_credential", user.id)
    audit_recorder(
        session,
        user,
        "mfa.sessions_revoked_on_disable",
        "mfa_credential",
        user.id,
        {"revoked_sessions": max(revoked.rowcount or 0, 0)},
    )
    session.commit()
    return {"status": "disabled", "sessions_revoked": True}


def regenerate_recovery_codes(
    session: Session,
    *,
    user: User,
    current_password: str,
    code: str,
    now: datetime,
    rate_limiter: AccountMfaRateLimiter,
    audit_recorder: Callable = record_audit,
) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    _require_rate_limit(user, rate_limiter)
    if not password_hash.verify(current_password, user.password_hash):
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.recovery_regeneration_authentication_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    credential = session.scalar(
        select(MfaCredential).where(
            MfaCredential.organization_id == user.organization_id,
            MfaCredential.user_id == user.id,
            MfaCredential.enabled_at.is_not(None),
            MfaCredential.pending_expires_at.is_(None),
            MfaCredential.last_used_counter.is_not(None),
        )
    )
    if credential is None:
        raise HTTPException(status_code=409, detail="MFA is not enabled")
    now = _utc(now)
    try:
        secret = decrypt_totp_secret(
            credential.encrypted_secret,
            organization_id=user.organization_id,
            user_id=user.id,
            keyring=_keyring(),
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA verification is unavailable") from exc

    matched_counter = verify_totp(secret, code, now.timestamp(), valid_window=1)
    if matched_counter is None or not consume_totp_counter(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        matched_counter=matched_counter,
        now=now,
    ):
        session.rollback()
        _record_failed_proof(
            session, user, rate_limiter,
            action="mfa.recovery_regeneration_proof_failed",
            entity_id=str(user.id),
            audit_recorder=audit_recorder,
        )
        raise HTTPException(status_code=401, detail="Invalid authenticator code")

    try:
        recovery_codes = issue_recovery_codes(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            count=RECOVERY_CODE_COUNT,
        )
        user.token_version += 1
        revoked = session.execute(
            update(AuthSession)
            .where(
                AuthSession.organization_id == user.organization_id,
                AuthSession.user_id == user.id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        audit_recorder(session, user, "mfa.recovery_codes_regenerated", "mfa_credential", user.id)
        audit_recorder(
            session,
            user,
            "mfa.sessions_revoked_on_recovery_regeneration",
            "mfa_credential",
            user.id,
            {"revoked_sessions": max(revoked.rowcount or 0, 0)},
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Recovery codes could not be regenerated") from exc

    return {
        "status": "regenerated",
        "recovery_codes": recovery_codes,
        "sessions_revoked": True,
    }
