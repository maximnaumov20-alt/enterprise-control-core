from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, MfaLoginChallenge, MfaRecoveryCode, Organization, User, UserRole
from app.mfa_challenge_store import (
    CHALLENGE_LOCK_SECONDS,
    MAX_CHALLENGE_ATTEMPTS,
    consume_login_challenge,
    consume_recovery_code,
    record_challenge_failure,
)


@pytest.fixture()
def database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        org = Organization(name="Challenge Store Test")
        session.add(org)
        session.flush()
        user = User(
            organization_id=org.id,
            email="challenge.store@example.com",
            full_name="Challenge Store",
            password_hash="test-hash",
            role=UserRole.admin,
        )
        session.add(user)
        session.flush()
        now = datetime.now(timezone.utc)
        challenge = MfaLoginChallenge(
            id="challenge-store-1",
            organization_id=org.id,
            user_id=user.id,
            token_hash="a" * 64,
            expires_at=now + timedelta(minutes=10),
        )
        recovery = MfaRecoveryCode(
            organization_id=org.id,
            user_id=user.id,
            code_hash="argon2id$" + "r" * 40,
        )
        session.add_all([challenge, recovery])
        session.commit()
        yield session, org, user, challenge, recovery, now
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _lock_challenge(session, org, user, challenge, now):
    for attempt in range(MAX_CHALLENGE_ATTEMPTS):
        assert record_challenge_failure(
            session,
            organization_id=org.id,
            user_id=user.id,
            challenge_id=challenge.id,
            now=now + timedelta(seconds=attempt),
        )
    session.commit()
    session.refresh(challenge)
    assert challenge.attempts == MAX_CHALLENGE_ATTEMPTS
    return challenge.locked_until.replace(tzinfo=timezone.utc)


def test_failed_challenge_attempts_are_counted_and_locked_atomically(database):
    session, org, user, challenge, _recovery, now = database
    locked_until = _lock_challenge(session, org, user, challenge, now)
    assert locked_until == now + timedelta(seconds=MAX_CHALLENGE_ATTEMPTS - 1 + CHALLENGE_LOCK_SECONDS)
    assert not record_challenge_failure(
        session,
        organization_id=org.id,
        user_id=user.id,
        challenge_id=challenge.id,
        now=now + timedelta(seconds=MAX_CHALLENGE_ATTEMPTS),
    )


def test_expired_lock_resets_attempt_counter_for_a_new_window(database):
    session, org, user, challenge, _recovery, now = database
    locked_until = _lock_challenge(session, org, user, challenge, now)
    after_lock = locked_until + timedelta(seconds=1)

    assert record_challenge_failure(
        session,
        organization_id=org.id,
        user_id=user.id,
        challenge_id=challenge.id,
        now=after_lock,
    )
    session.commit()
    session.refresh(challenge)
    assert challenge.attempts == 1
    assert challenge.locked_until is None


def test_challenge_can_be_consumed_after_temporary_lock_expires(database):
    session, org, user, challenge, _recovery, now = database
    locked_until = _lock_challenge(session, org, user, challenge, now)

    assert consume_login_challenge(
        session,
        organization_id=org.id,
        user_id=user.id,
        challenge_id=challenge.id,
        now=locked_until + timedelta(seconds=1),
    )
    session.commit()
    assert not consume_login_challenge(
        session,
        organization_id=org.id,
        user_id=user.id,
        challenge_id=challenge.id,
        now=locked_until + timedelta(seconds=2),
    )


def test_challenge_consumption_is_single_use(database):
    session, org, user, challenge, _recovery, now = database
    assert consume_login_challenge(
        session, organization_id=org.id, user_id=user.id, challenge_id=challenge.id, now=now
    )
    session.commit()
    assert not consume_login_challenge(
        session, organization_id=org.id, user_id=user.id, challenge_id=challenge.id, now=now
    )


def test_challenge_operations_are_tenant_and_user_scoped(database):
    session, _org, user, challenge, _recovery, now = database
    assert not consume_login_challenge(
        session,
        organization_id=user.organization_id + 100,
        user_id=user.id,
        challenge_id=challenge.id,
        now=now,
    )


def test_recovery_code_consumption_is_single_use(database):
    session, org, user, _challenge, recovery, now = database
    assert consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        recovery_code_id=recovery.id,
        now=now,
    )
    session.commit()
    assert not consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        recovery_code_id=recovery.id,
        now=now,
    )


@pytest.mark.parametrize("now", [datetime.now(), datetime.now(timezone.utc).replace(tzinfo=None)])
def test_store_rejects_naive_timestamps(database, now):
    session, org, user, challenge, _recovery, _aware_now = database
    with pytest.raises(ValueError):
        consume_login_challenge(
            session, organization_id=org.id, user_id=user.id, challenge_id=challenge.id, now=now
        )
