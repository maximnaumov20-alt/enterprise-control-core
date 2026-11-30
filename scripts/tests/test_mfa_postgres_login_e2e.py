"""PostgreSQL-backed MFA login API regression checks.

Run only inside the disposable CI API container after migrations:
    python /tmp/test_mfa_postgres_login_e2e.py
"""
from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from sqlalchemy import delete, select

from app import main
from app.main import (
    AuditEvent,
    AuthSession,
    MfaCredential,
    MfaLoginChallenge,
    MfaRecoveryCode,
    Organization,
    SessionLocal,
    User,
    UserRole,
    app,
    password_hash,
)
from app.mfa import generate_totp_secret, totp_code, verify_totp
from app.mfa_crypto import MFAEncryptionKeyring, encrypt_totp_secret
from app.mfa_recovery import hash_recovery_code


def _new_user(session, organization_id: int, suffix: str, label: str) -> User:
    user = User(
        organization_id=organization_id,
        email=f"mfa-e2e-{label}-{suffix}@example.invalid",
        full_name=f"MFA E2E {label}",
        password_hash=password_hash.hash("CI-only-password-12345"),
        role=UserRole.admin,
    )
    session.add(user)
    session.flush()
    return user


def _enable_mfa(session, user: User, secret: str, keyring, now: datetime) -> None:
    session.add(
        MfaCredential(
            organization_id=user.organization_id,
            user_id=user.id,
            encrypted_secret=encrypt_totp_secret(
                secret,
                organization_id=user.organization_id,
                user_id=user.id,
                keyring=keyring,
            ),
            enabled_at=now,
            pending_expires_at=None,
            last_used_counter=max(int(now.timestamp() // 30) - 1, 0),
            created_at=now,
            updated_at=now,
        )
    )


class _Response:
    def __init__(self, status_code: int, body: bytes, headers) -> None:
        self.status_code = status_code
        self.text = body.decode("utf-8", errors="replace")
        self.headers = headers

    def json(self) -> dict:
        return json.loads(self.text)


def _request(path: str, *, form: dict | None = None, payload: dict | None = None) -> _Response:
    headers = {}
    if form is not None:
        data = urlencode(form).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    else:
        data = json.dumps(payload or {}).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(f"http://127.0.0.1:8000{path}", data=data, headers=headers, method="POST")
    try:
        with urlopen(request, timeout=15) as response:
            return _Response(response.status, response.read(), response.headers)
    except HTTPError as error:
        return _Response(error.code, error.read(), error.headers)


def _login(email: str) -> dict:
    response = _request(
        "/api/v1/auth/token",
        form={"username": email, "password": "CI-only-password-12345"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _verify(challenge: str, code: str):
    return _request(
        "/api/v1/auth/mfa/challenge/verify",
        payload={"challenge_token": challenge, "code": code},
    )

def _assert_session_exists(token: str, user_id: int) -> str:
    payload = main.jwt.decode(
        token,
        main.SECRET_KEY,
        algorithms=["HS256"],
        issuer="ecc-api",
        audience="ecc-client",
    )
    with SessionLocal() as session:
        auth_session = session.get(AuthSession, payload["sid"])
        assert auth_session is not None
        assert auth_session.user_id == user_id
        assert auth_session.revoked_at is None
    return payload["sid"]


def main_test() -> None:
    if not main.DATABASE_URL.startswith(("postgresql://", "postgresql+")):
        raise RuntimeError("MFA E2E script must run against PostgreSQL, never SQLite")

    main.SECRET_KEY = "ci-only-mfa-e2e-secret-key-0123456789-abcdef"
    raw_key = b"0123456789abcdef0123456789abcdef"
    encoded_key = base64.urlsafe_b64encode(raw_key).decode("ascii").rstrip("=")
    import os
    os.environ["ECC_MFA_ENCRYPTION_KEY"] = encoded_key
    keyring = MFAEncryptionKeyring.from_environment()

    suffix = uuid4().hex
    now = datetime.now(timezone.utc)
    organization_ids: list[int] = []
    user_ids: list[int] = []

    try:
        with SessionLocal() as session:
            organization_a = Organization(name=f"ECC MFA E2E A {suffix}")
            organization_b = Organization(name=f"ECC MFA E2E B {suffix}")
            session.add_all([organization_a, organization_b])
            session.flush()
            organization_ids.extend([organization_a.id, organization_b.id])

            plain_user = _new_user(session, organization_a.id, suffix, "plain")
            totp_user = _new_user(session, organization_a.id, suffix, "totp")
            other_tenant_user = _new_user(session, organization_b.id, suffix, "other")
            expired_user = _new_user(session, organization_a.id, suffix, "expired")
            recovery_user = _new_user(session, organization_a.id, suffix, "recovery")
            throttle_user = _new_user(session, organization_a.id, suffix, "throttle")
            users = [
                plain_user, totp_user, other_tenant_user,
                expired_user, recovery_user, throttle_user,
            ]
            user_ids.extend(user.id for user in users)

            totp_secret = generate_totp_secret()
            other_secret = generate_totp_secret()
            expired_secret = generate_totp_secret()
            recovery_secret = generate_totp_secret()
            throttle_secret = generate_totp_secret()
            for user, secret in (
                (totp_user, totp_secret),
                (other_tenant_user, other_secret),
                (expired_user, expired_secret),
                (recovery_user, recovery_secret),
                (throttle_user, throttle_secret),
            ):
                _enable_mfa(session, user, secret, keyring, now)

            recovery_code = "A1B2C3D4E5F60718293A4B5C6D7E8F90"
            session.add(
                MfaRecoveryCode(
                    organization_id=recovery_user.organization_id,
                    user_id=recovery_user.id,
                    code_hash=hash_recovery_code(recovery_code),
                )
            )
            previous_session = AuthSession(
                id=str(uuid4()),
                organization_id=recovery_user.organization_id,
                user_id=recovery_user.id,
                token_version=recovery_user.token_version,
                created_at=now,
                last_seen_at=now,
                expires_at=now + timedelta(minutes=10),
            )
            session.add(previous_session)
            session.commit()
            plain_id = plain_user.id
            totp_id = totp_user.id
            other_tenant_id = other_tenant_user.id
            expired_id = expired_user.id
            recovery_id = recovery_user.id
            throttle_id = throttle_user.id
            previous_session_id = previous_session.id
            email_by_id = {user.id: user.email for user in users}

        # Users without MFA retain the normal password-to-session flow.
        plain = _login(email_by_id[plain_id])
        assert plain["mfa_required"] is False
        assert plain["challenge_token"] is None
        assert plain["access_token"]
        _assert_session_exists(plain["access_token"], plain_id)

        # Password authentication for an MFA user creates only a challenge.
        challenge = _login(email_by_id[totp_id])
        assert challenge["mfa_required"] is True
        assert challenge["access_token"] is None
        assert challenge["challenge_token"]
        with SessionLocal() as session:
            assert session.scalar(
                select(AuthSession.id).where(AuthSession.user_id == totp_id)
            ) is None

        # A valid code belonging to another tenant cannot complete this challenge.
        wrong_tenant = _verify(
            challenge["challenge_token"],
            totp_code(other_secret, timestamp=datetime.now(timezone.utc).timestamp()),
        )
        assert wrong_tenant.status_code == 401, wrong_tenant.text

        verified = _verify(
            challenge["challenge_token"],
            totp_code(totp_secret, timestamp=datetime.now(timezone.utc).timestamp()),
        )
        assert verified.status_code == 200, verified.text
        assert verified.json()["mfa_required"] is False
        _assert_session_exists(verified.json()["access_token"], totp_id)

        replay = _verify(
            challenge["challenge_token"],
            totp_code(totp_secret, timestamp=datetime.now(timezone.utc).timestamp()),
        )
        assert replay.status_code == 401

        # An expired persisted challenge cannot issue a session.
        expired = _login(email_by_id[expired_id])
        expired_hash = hashlib.sha256(
            expired["challenge_token"].encode("utf-8")
        ).hexdigest()
        with SessionLocal() as session:
            row = session.scalar(
                select(MfaLoginChallenge).where(
                    MfaLoginChallenge.token_hash == expired_hash
                )
            )
            assert row is not None
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            session.commit()
        expired_result = _verify(
            expired["challenge_token"],
            totp_code(expired_secret, timestamp=datetime.now(timezone.utc).timestamp()),
        )
        assert expired_result.status_code == 401
        with SessionLocal() as session:
            assert session.scalar(
                select(AuthSession.id).where(AuthSession.user_id == expired_id)
            ) is None

        # Recovery login consumes exactly one code and revokes older sessions.
        recovery = _login(email_by_id[recovery_id])
        recovered = _verify(recovery["challenge_token"], recovery_code)
        assert recovered.status_code == 200, recovered.text
        _assert_session_exists(recovered.json()["access_token"], recovery_id)
        with SessionLocal() as session:
            stored_code = session.scalar(
                select(MfaRecoveryCode).where(
                    MfaRecoveryCode.user_id == recovery_id
                )
            )
            old_session = session.get(AuthSession, previous_session_id)
            recovered_user = session.get(User, recovery_id)
            assert stored_code is not None and stored_code.consumed_at is not None
            assert old_session is not None and old_session.revoked_at is not None
            assert recovered_user is not None and recovered_user.token_version == 2

        # Account-scoped throttling blocks a sixth invalid proof, independently
        # of the per-challenge attempt ceiling.
        throttled = _login(email_by_id[throttle_id])
        invalid_code = next(
            candidate
            for candidate in (f"{value:06d}" for value in range(1_000_000))
            if verify_totp(
                throttle_secret,
                candidate,
                datetime.now(timezone.utc).timestamp(),
                valid_window=1,
            ) is None
        )
        for _ in range(5):
            failed = _verify(throttled["challenge_token"], invalid_code)
            assert failed.status_code == 401, failed.text
        blocked = _verify(throttled["challenge_token"], invalid_code)
        assert blocked.status_code == 429, blocked.text
        assert int(blocked.headers["Retry-After"]) > 0
        with SessionLocal() as session:
            assert session.scalar(
                select(AuthSession.id).where(AuthSession.user_id == throttle_id)
            ) is None

        print(
            "PASS: PostgreSQL MFA login API "
            "(non-MFA login, second-factor gate, tenant isolation, TOTP replay, "
            "challenge expiry, recovery one-time use/session revocation, account throttling)"
        )
    finally:
        if organization_ids:
            with SessionLocal() as session:
                session.execute(
                    delete(AuditEvent).where(
                        AuditEvent.organization_id.in_(organization_ids)
                    )
                )
                session.execute(
                    delete(AuthSession).where(
                        AuthSession.organization_id.in_(organization_ids)
                    )
                )
                session.execute(
                    delete(MfaRecoveryCode).where(
                        MfaRecoveryCode.organization_id.in_(organization_ids)
                    )
                )
                session.execute(
                    delete(MfaLoginChallenge).where(
                        MfaLoginChallenge.organization_id.in_(organization_ids)
                    )
                )
                session.execute(
                    delete(MfaCredential).where(
                        MfaCredential.organization_id.in_(organization_ids)
                    )
                )
                if user_ids:
                    session.execute(delete(User).where(User.id.in_(user_ids)))
                session.execute(
                    delete(Organization).where(Organization.id.in_(organization_ids))
                )
                session.commit()


if __name__ == "__main__":
    main_test()
