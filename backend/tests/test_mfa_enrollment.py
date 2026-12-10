from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient

import app.main as main_module

from app.main import (
    AuditEvent,
    AuthSession,
    Base,
    MfaCredential,
    MfaRecoveryCode,
    Organization,
    User,
    UserRole,
    password_hash,
    record_audit as persist_audit,
)
from app.mfa import generate_totp_secret, totp_code, verify_totp
from app.mfa_crypto import MFAEncryptionKeyring
from app.mfa_enrollment import (
    confirm_enrollment,
    disable_mfa,
    get_mfa_status,
    regenerate_recovery_codes,
    start_enrollment,
)
from app.mfa_rate_limiter import AccountMfaRateLimiter
from app.mfa_recovery import verify_recovery_code


@pytest.fixture()
def enrollment_context(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv(
        "ECC_MFA_ENCRYPTION_KEY",
        "dGVzdC1vbmx5LW1mYS1lbmNyeXB0aW9uLWtleS0zMmI",
    )
    MFAEncryptionKeyring.from_environment()
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    organization = Organization(name="MFA Enrollment Test")
    session.add(organization)
    session.flush()
    user = User(
        organization_id=organization.id,
        email="enrollment@example.com",
        full_name="Enrollment User",
        password_hash=password_hash.hash("correct-password-123"),
        role=UserRole.admin,
    )
    session.add(user)
    session.commit()
    limiter = AccountMfaRateLimiter(
        max_attempts=5, window_seconds=300, require_shared_store=False
    )
    try:
        yield session, user, limiter
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _start(session, user, limiter, now):
    return start_enrollment(
        session,
        user=user,
        current_password="correct-password-123",
        now=now,
        rate_limiter=limiter,
    )


def _confirm(session, user, limiter, secret, now):
    return confirm_enrollment(
        session,
        user=user,
        code=totp_code(secret, timestamp=now.timestamp()),
        now=now,
        rate_limiter=limiter,
    )


def _verification_session_after_request_failure(session):
    # get_session() uses a context-managed SQLAlchemy Session. Exiting that
    # context closes the session and rolls back any uncommitted unit of work.
    bind = session.get_bind()
    session.close()
    return sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)()


def test_enrollment_issues_hashed_recovery_codes_and_status(enrollment_context):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    assert started["status"] == "pending"
    assert started["provisioning_uri"].startswith("otpauth://totp/")
    assert get_mfa_status(session, user=user)["status"] == "pending"

    confirmed = _confirm(session, user, limiter, started["secret"], now)
    assert confirmed["status"] == "enabled"
    assert confirmed["sessions_revoked"] is True
    codes = confirmed["recovery_codes"]
    assert len(codes) == 10
    assert get_mfa_status(session, user=user) == {
        "status": "enabled",
        "enabled": True,
        "recovery_codes_remaining": 10,
    }

    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()
    assert len(rows) == 10
    assert all(code not in row.code_hash for code in codes for row in rows)
    assert any(verify_recovery_code(codes[0], row.code_hash) for row in rows)


def test_enrollment_confirmation_rejects_invalid_code_and_records_failure(enrollment_context):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    invalid = next(
        candidate for candidate in (f"{value:06d}" for value in range(1_000_000))
        if verify_totp(started["secret"], candidate, now.timestamp()) is None
    )
    with pytest.raises(HTTPException) as error:
        confirm_enrollment(
            session,
            user=user,
            code=invalid,
            now=now,
            rate_limiter=limiter,
        )
    assert error.value.status_code == 401
    assert limiter.retry_after(user.organization_id, user.id) is None
    assert get_mfa_status(session, user=user)["enabled"] is False


def test_expired_pending_enrollment_cannot_be_confirmed(enrollment_context):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    expired_at = now + timedelta(minutes=11)
    with pytest.raises(HTTPException) as error:
        _confirm(session, user, limiter, started["secret"], expired_at)
    assert error.value.status_code == 409
    assert get_mfa_status(session, user=user)["enabled"] is False


def test_disabling_mfa_requires_fresh_factor_and_revokes_sessions(enrollment_context):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    _confirm(session, user, limiter, started["secret"], now)
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()

    next_step = now + timedelta(seconds=30)
    result = disable_mfa(
        session,
        user=user,
        current_password="correct-password-123",
        code=totp_code(started["secret"], timestamp=next_step.timestamp()),
        now=next_step,
        rate_limiter=limiter,
    )
    assert result == {"status": "disabled", "sessions_revoked": True}
    assert session.get(MfaCredential, (user.organization_id, user.id)) is None
    session.refresh(user)
    session.refresh(auth_session)
    assert user.token_version == 3
    assert auth_session.revoked_at is not None
    assert get_mfa_status(session, user=user)["enabled"] is False


def test_recovery_code_regeneration_replaces_old_codes_and_revokes_sessions(enrollment_context):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    initial = _confirm(session, user, limiter, started["secret"], now)
    old_codes = initial["recovery_codes"]
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()

    next_step = now + timedelta(seconds=30)
    result = regenerate_recovery_codes(
        session,
        user=user,
        current_password="correct-password-123",
        code=totp_code(started["secret"], timestamp=next_step.timestamp()),
        now=next_step,
        rate_limiter=limiter,
    )
    assert result["status"] == "regenerated"
    new_codes = result["recovery_codes"]
    assert len(new_codes) == 10
    assert set(new_codes).isdisjoint(old_codes)
    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()
    assert len(rows) == 10
    assert not any(verify_recovery_code(old_codes[0], row.code_hash) for row in rows)
    assert any(verify_recovery_code(new_codes[0], row.code_hash) for row in rows)
    session.refresh(user)
    session.refresh(auth_session)
    assert user.token_version == 3
    assert auth_session.revoked_at is not None


def test_disabling_mfa_rolls_back_all_changes_when_audit_write_fails(
    enrollment_context, monkeypatch: pytest.MonkeyPatch
):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    _confirm(session, user, limiter, started["secret"], now)
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()
    original_token_version = user.token_version
    initial_audit_ids = set(session.scalars(select(AuditEvent.id)).all())

    audit_calls = 0

    def fail_audit(*args, **kwargs):
        nonlocal audit_calls
        audit_calls += 1
        if audit_calls == 2:
            raise RuntimeError("simulated audit persistence failure")
        persist_audit(*args, **kwargs)

    monkeypatch.setattr("app.mfa_enrollment.record_audit", fail_audit)
    next_step = now + timedelta(seconds=30)
    with pytest.raises(RuntimeError, match="simulated audit persistence failure"):
        disable_mfa(
            session,
            user=user,
            current_password="correct-password-123",
            code=totp_code(started["secret"], timestamp=next_step.timestamp()),
            now=next_step,
            rate_limiter=limiter,
        )

    verification_session = _verification_session_after_request_failure(session)
    verified_user = verification_session.get(User, user.id)
    verified_auth_session = verification_session.get(AuthSession, auth_session.id)
    assert verified_user is not None
    assert verified_auth_session is not None
    assert verified_user.token_version == original_token_version
    assert verified_auth_session.revoked_at is None
    assert verification_session.get(
        MfaCredential, (user.organization_id, user.id)
    ) is not None
    recovery_codes = verification_session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()
    assert len(recovery_codes) == 10
    assert all(item.consumed_at is None for item in recovery_codes)
    assert set(verification_session.scalars(select(AuditEvent.id)).all()) == initial_audit_ids
    verification_session.close()


def test_confirming_mfa_rolls_back_when_audit_write_fails(enrollment_context, monkeypatch):
    import app.mfa_enrollment as enrollment_module

    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()
    initial_token_version = user.token_version
    initial_audit_ids = set(session.scalars(select(AuditEvent.id)).all())

    audit_calls = 0

    def fail_audit(*args, **kwargs):
        nonlocal audit_calls
        audit_calls += 1
        if audit_calls == 2:
            raise RuntimeError("simulated audit persistence failure")
        persist_audit(*args, **kwargs)

    monkeypatch.setattr(enrollment_module, "record_audit", fail_audit)
    with pytest.raises(RuntimeError, match="simulated audit persistence failure"):
        _confirm(session, user, limiter, started["secret"], now)

    verification_session = _verification_session_after_request_failure(session)
    credential = verification_session.get(MfaCredential, (user.organization_id, user.id))
    verified_user = verification_session.get(User, user.id)
    verified_auth_session = verification_session.get(AuthSession, auth_session.id)
    recovery_codes = verification_session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == user.organization_id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()

    assert credential is not None
    assert credential.enabled_at is None
    assert credential.pending_expires_at is not None
    assert credential.last_used_counter is None
    assert recovery_codes == []
    assert verified_user is not None
    assert verified_user.token_version == initial_token_version
    assert verified_auth_session is not None
    assert verified_auth_session.revoked_at is None
    assert set(verification_session.scalars(select(AuditEvent.id)).all()) == initial_audit_ids
    verification_session.close()


def test_recovery_code_regeneration_rolls_back_when_audit_write_fails(
    enrollment_context, monkeypatch
):
    import app.mfa_enrollment as enrollment_module

    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    initial = _confirm(session, user, limiter, started["secret"], now)
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()

    credential = session.get(MfaCredential, (user.organization_id, user.id))
    assert credential is not None
    initial_counter = credential.last_used_counter
    initial_codes = {
        row.id: row.code_hash
        for row in session.scalars(
            select(MfaRecoveryCode).where(
                MfaRecoveryCode.organization_id == user.organization_id,
                MfaRecoveryCode.user_id == user.id,
            )
        ).all()
    }
    initial_token_version = user.token_version
    initial_audit_ids = set(session.scalars(select(AuditEvent.id)).all())
    next_step = now + timedelta(seconds=30)

    audit_calls = 0

    def fail_audit(*args, **kwargs):
        nonlocal audit_calls
        audit_calls += 1
        if audit_calls == 2:
            raise RuntimeError("simulated audit persistence failure")
        persist_audit(*args, **kwargs)

    monkeypatch.setattr(enrollment_module, "record_audit", fail_audit)
    with pytest.raises(RuntimeError, match="simulated audit persistence failure"):
        regenerate_recovery_codes(
            session,
            user=user,
            current_password="correct-password-123",
            code=totp_code(started["secret"], timestamp=next_step.timestamp()),
            now=next_step,
            rate_limiter=limiter,
        )

    verification_session = _verification_session_after_request_failure(session)
    verified_credential = verification_session.get(
        MfaCredential, (user.organization_id, user.id)
    )
    verified_user = verification_session.get(User, user.id)
    verified_auth_session = verification_session.get(AuthSession, auth_session.id)
    restored_codes = {
        row.id: row.code_hash
        for row in verification_session.scalars(
            select(MfaRecoveryCode).where(
                MfaRecoveryCode.organization_id == user.organization_id,
                MfaRecoveryCode.user_id == user.id,
            )
        ).all()
    }

    assert restored_codes == initial_codes
    assert verified_credential is not None
    assert verified_credential.last_used_counter == initial_counter
    assert verified_user is not None
    assert verified_user.token_version == initial_token_version
    assert verified_auth_session is not None
    assert verified_auth_session.revoked_at is None
    assert set(verification_session.scalars(select(AuditEvent.id)).all()) == initial_audit_ids
    verification_session.close()

def test_mfa_disable_http_request_rolls_back_when_audit_write_fails(
    enrollment_context, monkeypatch: pytest.MonkeyPatch
):
    session, user, limiter = enrollment_context
    now = datetime.now(timezone.utc)
    started = _start(session, user, limiter, now)
    _confirm(session, user, limiter, started["secret"], now)
    auth_session = AuthSession(
        id=str(uuid4()),
        organization_id=user.organization_id,
        user_id=user.id,
        token_version=user.token_version,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=20),
    )
    session.add(auth_session)
    session.commit()

    credential = session.get(MfaCredential, (user.organization_id, user.id))
    assert credential is not None
    initial_counter = credential.last_used_counter
    initial_token_version = user.token_version
    initial_audit_ids = set(session.scalars(select(AuditEvent.id)).all())
    initial_codes = {
        row.id: row.code_hash
        for row in session.scalars(
            select(MfaRecoveryCode).where(
                MfaRecoveryCode.organization_id == user.organization_id,
                MfaRecoveryCode.user_id == user.id,
            )
        ).all()
    }
    # Release the StaticPool connection before TestClient opens the request session.
    session.commit()

    audit_calls = 0

    def fail_second_audit_write(*args, **kwargs):
        nonlocal audit_calls
        audit_calls += 1
        if audit_calls == 2:
            raise RuntimeError("simulated audit persistence failure")
        persist_audit(*args, **kwargs)

    import app.mfa_enrollment as enrollment_module

    monkeypatch.setattr(enrollment_module, "record_audit", fail_second_audit_write)
    monkeypatch.setattr(main_module, "mfa_account_rate_limiter", limiter)

    request_factory = sessionmaker(
        bind=session.get_bind(), autoflush=False, expire_on_commit=False
    )

    # Exercise the real get_session dependency while directing it to the isolated test DB.
    monkeypatch.setattr(main_module, "SessionLocal", request_factory)

    def override_current_user(request_session=Depends(main_module.get_session)):
        return request_session.get(User, user.id)

    monkeypatch.setitem(
        main_module.app.dependency_overrides,
        main_module.get_current_user,
        override_current_user,
    )

    next_step = datetime.now(timezone.utc) + timedelta(seconds=30)
    code = totp_code(started["secret"], timestamp=next_step.timestamp())
    with TestClient(main_module.app, raise_server_exceptions=False) as client:
        response = client.post(
            "/api/v1/auth/mfa/disable",
            json={"current_password": "correct-password-123", "code": code},
        )

    assert response.status_code == 500
    assert audit_calls == 2

    with request_factory() as verification_session:
        verified_user = verification_session.get(User, user.id)
        verified_auth_session = verification_session.get(AuthSession, auth_session.id)
        verified_credential = verification_session.get(
            MfaCredential, (user.organization_id, user.id)
        )
        recovery_codes = verification_session.scalars(
            select(MfaRecoveryCode).where(
                MfaRecoveryCode.organization_id == user.organization_id,
                MfaRecoveryCode.user_id == user.id,
            )
        ).all()

        assert verified_user is not None
        assert verified_user.token_version == initial_token_version
        assert verified_auth_session is not None
        assert verified_auth_session.revoked_at is None
        assert verified_credential is not None
        assert verified_credential.last_used_counter == initial_counter
        restored_codes = {row.id: row.code_hash for row in recovery_codes}
        assert restored_codes == initial_codes
        assert all(item.consumed_at is None for item in recovery_codes)
        assert set(
            verification_session.scalars(select(AuditEvent.id)).all()
        ) == initial_audit_ids
