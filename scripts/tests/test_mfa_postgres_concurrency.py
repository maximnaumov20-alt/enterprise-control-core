"""PostgreSQL-only concurrency regression checks for MFA persistence.

Run inside the API container against the disposable CI PostgreSQL database:
    python /tmp/test_mfa_postgres_concurrency.py
"""
from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

from sqlalchemy import delete, select

from app.main import (
    MfaCredential,
    MfaLoginChallenge,
    MfaRecoveryCode,
    Organization,
    SessionLocal,
    User,
    UserRole,
)
from app.mfa_challenge_store import consume_login_challenge, consume_recovery_code
from app.mfa_recovery import verify_recovery_code
from app.mfa_recovery_store import issue_recovery_codes
from app.mfa_store import consume_totp_counter


def race(operation):
    barrier = Barrier(2)

    def worker():
        with SessionLocal() as session:
            barrier.wait(timeout=15)
            result = operation(session)
            session.commit()
            return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(worker) for _ in range(2)]
        return [future.result(timeout=45) for future in futures]


def main() -> None:
    now = datetime.now(timezone.utc)
    suffix = uuid4().hex
    organization = Organization(name=f"ECC MFA PG concurrency {suffix}")
    user = User(
        organization_id=0,
        email=f"mfa-pg-{suffix}@example.invalid",
        full_name="MFA PostgreSQL concurrency test",
        password_hash="test-only-not-authenticatable",
        role=UserRole.admin,
    )

    with SessionLocal() as session:
        session.add(organization)
        session.flush()
        user.organization_id = organization.id
        session.add(user)
        session.flush()

        credential = MfaCredential(
            organization_id=organization.id,
            user_id=user.id,
            encrypted_secret="v1.ci-placeholder",
            enabled_at=now,
            pending_expires_at=None,
            last_used_counter=100,
        )
        challenge = MfaLoginChallenge(
            id=str(uuid4()),
            organization_id=organization.id,
            user_id=user.id,
            token_hash=hashlib.sha256(suffix.encode()).hexdigest(),
            token_version=user.token_version,
            attempts=0,
            expires_at=now + timedelta(minutes=5),
        )
        recovery = MfaRecoveryCode(
            organization_id=organization.id,
            user_id=user.id,
            code_hash="argon2id$" + ("x" * 48),
        )
        session.add_all([credential, challenge, recovery])
        session.commit()
        organization_id, user_id = organization.id, user.id
        challenge_id, recovery_id = challenge.id, recovery.id

    try:
        # The conditional UPDATE must allow exactly one concurrent consumer of a
        # single TOTP counter, even when both transactions begin at the same time.
        totp_results = race(
            lambda session: consume_totp_counter(
                session,
                organization_id=organization_id,
                user_id=user_id,
                matched_counter=101,
                now=now + timedelta(seconds=1),
            )
        )
        assert sorted(totp_results) == [False, True], totp_results
        with SessionLocal() as session:
            stored = session.get(MfaCredential, (organization_id, user_id))
            assert stored is not None and stored.last_used_counter == 101

        # A challenge is single-use under two independent PostgreSQL transactions.
        challenge_results = race(
            lambda session: consume_login_challenge(
                session,
                organization_id=organization_id,
                user_id=user_id,
                challenge_id=challenge_id,
                now=now + timedelta(seconds=2),
            )
        )
        assert sorted(challenge_results) == [False, True], challenge_results

        # Recovery-code consumption has the same one-winner property.
        recovery_results = race(
            lambda session: consume_recovery_code(
                session,
                organization_id=organization_id,
                user_id=user_id,
                recovery_code_id=recovery_id,
                now=now + timedelta(seconds=3),
            )
        )
        assert sorted(recovery_results) == [False, True], recovery_results

        # SELECT FOR UPDATE on the enabled credential must serialize two complete
        # replacement transactions. Only the final committed batch may remain valid.
        batches = race(
            lambda session: issue_recovery_codes(
                session,
                organization_id=organization_id,
                user_id=user_id,
                count=2,
            )
        )
        with SessionLocal() as session:
            rows = session.scalars(
                select(MfaRecoveryCode).where(
                    MfaRecoveryCode.organization_id == organization_id,
                    MfaRecoveryCode.user_id == user_id,
                    MfaRecoveryCode.consumed_at.is_(None),
                )
            ).all()
            assert len(rows) == 2, f"expected exactly two current codes, got {len(rows)}"
            valid_batches = [
                batch
                for batch in batches
                if all(
                    sum(verify_recovery_code(code, row.code_hash) for row in rows) == 1
                    for code in batch
                )
            ]
            assert len(valid_batches) == 1, (
                "concurrent replacement left zero or multiple batches valid"
            )
            assert all(
                sum(verify_recovery_code(code, row.code_hash) for row in rows) == 0
                for batch in batches
                if batch is not valid_batches[0]
                for code in batch
            )

        print(
            "PASS: PostgreSQL MFA concurrency "
            "(TOTP counter, login challenge, recovery consumption, recovery replacement)"
        )
    finally:
        # The database is disposable CI state; remove only records created above.
        with SessionLocal() as session:
            session.execute(
                delete(MfaRecoveryCode).where(
                    MfaRecoveryCode.organization_id == organization_id
                )
            )
            session.execute(
                delete(MfaLoginChallenge).where(
                    MfaLoginChallenge.organization_id == organization_id
                )
            )
            session.execute(
                delete(MfaCredential).where(
                    MfaCredential.organization_id == organization_id
                )
            )
            session.execute(delete(User).where(User.id == user_id))
            session.execute(
                delete(Organization).where(Organization.id == organization_id)
            )
            session.commit()


if __name__ == "__main__":
    main()
