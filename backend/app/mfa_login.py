"""Second-factor login challenge issuance and verification."""
from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit_service import record_audit
from app.models import AuthSession, MfaCredential, MfaLoginChallenge, User
from app.mfa import verify_totp
from app.mfa_challenge_store import consume_login_challenge, record_challenge_failure
from app.mfa_crypto import MFAEncryptionKeyring, decrypt_totp_secret
from app.mfa_rate_limiter import AccountMfaRateLimiter, RateLimitBackendUnavailable
from app.mfa_recovery_verify import verify_and_consume_recovery_code
from app.mfa_store import consume_totp_counter

CHALLENGE_TTL_SECONDS = 300


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def issue_login_challenge(
    session: Session,
    user: User,
    now: datetime,
) -> tuple[str, int]:
    """Persist only a hash of a random challenge token; caller owns commit."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    token = secrets.token_urlsafe(32)
    session.add(
        MfaLoginChallenge(
            id=str(uuid4()),
            organization_id=user.organization_id,
            user_id=user.id,
            token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
            token_version=user.token_version,
            attempts=0,
            expires_at=now + timedelta(seconds=CHALLENGE_TTL_SECONDS),
        )
    )
    session.flush()
    return token, CHALLENGE_TTL_SECONDS


def verify_login_challenge(
    session: Session,
    *,
    challenge_token: str,
    presented_code: str,
    now: datetime,
    rate_limiter: AccountMfaRateLimiter,
    audit_recorder: Callable = record_audit,
    token_issuer: Callable[[User, str], str],
    token_lifetime_minutes: int,
):
    """Consume one valid TOTP/recovery proof and issue a session in one transaction."""
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")

    token_hash = hashlib.sha256(challenge_token.encode("utf-8")).hexdigest()
    challenge = session.scalar(
        select(MfaLoginChallenge).where(MfaLoginChallenge.token_hash == token_hash)
    )
    if challenge is None or challenge.consumed_at is not None:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

    now = _utc(now)
    if _utc(challenge.expires_at) <= now:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")
    if challenge.locked_until is not None and _utc(challenge.locked_until) > now:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

    user = session.scalar(
        select(User).where(
            User.id == challenge.user_id,
            User.organization_id == challenge.organization_id,
            User.token_version == challenge.token_version,
            User.is_active.is_(True),
        )
    )
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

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
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

    try:
        keyring = MFAEncryptionKeyring.from_environment()
        secret = decrypt_totp_secret(
            credential.encrypted_secret,
            organization_id=user.organization_id,
            user_id=user.id,
            keyring=keyring,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA verification is unavailable") from exc

    matched_counter = verify_totp(secret, presented_code, now.timestamp(), valid_window=1)
    accepted = False
    used_recovery_code = False
    if matched_counter is not None:
        accepted = consume_totp_counter(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            matched_counter=matched_counter,
            now=now,
        )

    if not accepted:
        used_recovery_code = verify_and_consume_recovery_code(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            presented_code=presented_code,
            now=now,
        )
        accepted = used_recovery_code

    if not accepted:
        try:
            record_challenge_failure(
                session,
                organization_id=user.organization_id,
                user_id=user.id,
                challenge_id=challenge.id,
                now=now,
            )
            rate_limiter.record_failure(user.organization_id, user.id)
            audit_recorder(
                session, user, "mfa.login_failed", "mfa_login_challenge", challenge.id
            )
            session.commit()
        except RateLimitBackendUnavailable as exc:
            session.rollback()
            raise HTTPException(
                status_code=503, detail="Authentication temporarily unavailable"
            ) from exc
        except Exception:
            session.rollback()
            raise
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

    if not consume_login_challenge(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        challenge_id=challenge.id,
        now=now,
    ):
        session.rollback()
        raise HTTPException(status_code=401, detail="Invalid or expired MFA challenge")

    if used_recovery_code:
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
        audit_recorder(
            session, user, "mfa.recovery_code_used", "mfa_login_challenge", challenge.id
        )
        audit_recorder(
            session,
            user,
            "mfa.sessions_revoked_on_recovery",
            "mfa_login_challenge",
            challenge.id,
            {"revoked_sessions": max(revoked.rowcount or 0, 0)},
        )

    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=token_lifetime_minutes),
    )
    session.add(auth_session)
    audit_recorder(
        session, user, "mfa.login_verified", "auth_session", auth_session.id
    )
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(
            status_code=503, detail="Unable to create an authenticated session"
        ) from exc

    return {
        "access_token": token_issuer(user, auth_session.id),
        "token_type": "bearer",
        "expires_in": token_lifetime_minutes * 60,
        "mfa_required": False,
        "challenge_token": None,
        "challenge_expires_in": None,
    }
