from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, MfaCredential, MfaLoginChallenge, MfaRecoveryCode, Organization, User, UserRole


@pytest.fixture()
def database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        org_a = Organization(name="MFA Company A")
        org_b = Organization(name="MFA Company B")
        session.add_all([org_a, org_b])
        session.flush()
        user = User(
            organization_id=org_a.id,
            email="mfa.user@example.com",
            full_name="MFA User",
            password_hash="test-only-hash",
            role=UserRole.admin,
        )
        session.add(user)
        session.commit()
        yield session, org_a, org_b, user
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_pending_credential_can_be_confirmed_with_consumed_counter(database):
    session, org_a, _org_b, user = database
    now = datetime.now(timezone.utc)
    credential = MfaCredential(
        organization_id=org_a.id,
        user_id=user.id,
        encrypted_secret="v1.test-encrypted-payload",
        pending_expires_at=now + timedelta(minutes=10),
    )
    session.add(credential)
    session.commit()

    credential.pending_expires_at = None
    credential.enabled_at = now
    credential.last_used_counter = 123
    session.commit()

    assert credential.enabled_at == now
    assert credential.pending_expires_at is None
    assert credential.last_used_counter == 123


def test_credential_is_unique_per_user(database):
    session, org_a, _org_b, user = database
    now = datetime.now(timezone.utc)
    session.add(
        MfaCredential(
            organization_id=org_a.id,
            user_id=user.id,
            encrypted_secret="v1.first",
            pending_expires_at=now + timedelta(minutes=10),
        )
    )
    session.commit()

    session.add(
        MfaCredential(
            organization_id=org_a.id,
            user_id=user.id,
            encrypted_secret="v1.second",
            pending_expires_at=now + timedelta(minutes=10),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_composite_foreign_key_prevents_cross_tenant_credential(database):
    session, _org_a, org_b, user = database
    session.add(
        MfaCredential(
            organization_id=org_b.id,
            user_id=user.id,
            encrypted_secret="v1.cross-tenant",
            pending_expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


@pytest.mark.parametrize(
    "enabled_at,pending_expires_at,last_used_counter",
    [
        (None, None, None),
        (None, datetime.now(timezone.utc), 1),
        (datetime.now(timezone.utc), None, None),
        (datetime.now(timezone.utc), datetime.now(timezone.utc), 1),
        (None, datetime.now(timezone.utc), -1),
    ],
)
def test_invalid_enrollment_or_replay_counter_states_are_rejected(
    database, enabled_at, pending_expires_at, last_used_counter
):
    session, org_a, _org_b, user = database
    session.add(
        MfaCredential(
            organization_id=org_a.id,
            user_id=user.id,
            encrypted_secret="v1.test",
            enabled_at=enabled_at,
            pending_expires_at=pending_expires_at,
            last_used_counter=last_used_counter,
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()



def test_challenge_and_recovery_records_are_tenant_scoped(database):
    session, org_a, org_b, user = database
    now = datetime.now(timezone.utc)
    session.add_all([
        MfaLoginChallenge(id="challenge-a", organization_id=org_a.id, user_id=user.id, token_hash="a" * 64, expires_at=now + timedelta(minutes=5)),
        MfaRecoveryCode(organization_id=org_a.id, user_id=user.id, code_hash="argon2id$" + "x" * 40),
    ])
    session.commit()
    challenge = session.query(MfaLoginChallenge).one()
    assert challenge.attempts == 0
    assert challenge.token_version == 1
    assert session.query(MfaRecoveryCode).one().consumed_at is None

    session.add(MfaLoginChallenge(id="challenge-b", organization_id=org_b.id, user_id=user.id, token_hash="b" * 64, expires_at=now + timedelta(minutes=5)))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()

    session.add(MfaRecoveryCode(organization_id=org_b.id, user_id=user.id, code_hash="argon2id$" + "y" * 40))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_challenge_rejects_invalid_attempt_count_and_token_hash(database):
    session, org_a, _org_b, user = database
    now = datetime.now(timezone.utc)
    for challenge_id, token_hash, attempts in [("bad-attempts", "c" * 64, 11), ("bad-hash", "short", 0)]:
        session.add(MfaLoginChallenge(id=challenge_id, organization_id=org_a.id, user_id=user.id, token_hash=token_hash, attempts=attempts, expires_at=now + timedelta(minutes=5)))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()


def test_recovery_code_hash_is_unique_per_user(database):
    session, org_a, _org_b, user = database
    code_hash = "argon2id$" + "z" * 40
    session.add_all([
        MfaRecoveryCode(organization_id=org_a.id, user_id=user.id, code_hash=code_hash),
        MfaRecoveryCode(organization_id=org_a.id, user_id=user.id, code_hash=code_hash),
    ])
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
