from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, MfaCredential, Organization, User, UserRole
from app.mfa_store import confirm_pending_credential, consume_totp_counter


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
    now = datetime.now(timezone.utc)
    with factory() as session:
        org = Organization(name="MFA Atomic Store")
        session.add(org)
        session.flush()
        user = User(
            organization_id=org.id,
            email="atomic@example.com",
            full_name="Atomic MFA User",
            password_hash="test-only-hash",
            role=UserRole.admin,
        )
        session.add(user)
        session.flush()
        credential = MfaCredential(
            organization_id=org.id,
            user_id=user.id,
            encrypted_secret="v1.test-envelope",
            pending_expires_at=now + timedelta(minutes=10),
        )
        session.add(credential)
        session.commit()
        yield factory, org.id, user.id, now
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_confirmation_atomically_activates_and_consumes_initial_counter(database):
    factory, org_id, user_id, now = database
    with factory() as session:
        assert confirm_pending_credential(
            session,
            organization_id=org_id,
            user_id=user_id,
            matched_counter=1234,
            now=now,
        )
        session.commit()

    with factory() as session:
        credential = session.get(MfaCredential, (org_id, user_id))
        assert credential is not None
        # SQLite drops timezone metadata on round-trip; the stored UTC wall time is unchanged.
        assert credential.enabled_at.replace(tzinfo=timezone.utc) == now
        assert credential.pending_expires_at is None
        assert credential.last_used_counter == 1234


def test_expired_pending_credential_cannot_be_confirmed(database):
    factory, org_id, user_id, now = database
    with factory() as session:
        assert not confirm_pending_credential(
            session,
            organization_id=org_id,
            user_id=user_id,
            matched_counter=1234,
            now=now + timedelta(minutes=11),
        )
        session.rollback()


def test_pending_confirmation_cannot_be_replayed(database):
    factory, org_id, user_id, now = database
    with factory() as session:
        assert confirm_pending_credential(
            session, organization_id=org_id, user_id=user_id,
            matched_counter=1234, now=now,
        )
        session.commit()
    with factory() as session:
        assert not confirm_pending_credential(
            session, organization_id=org_id, user_id=user_id,
            matched_counter=1234, now=now + timedelta(seconds=1),
        )
        session.rollback()


def test_only_strictly_newer_totp_counter_can_be_consumed(database):
    factory, org_id, user_id, now = database
    with factory() as session:
        assert confirm_pending_credential(
            session, organization_id=org_id, user_id=user_id,
            matched_counter=1234, now=now,
        )
        session.commit()

    with factory() as session:
        assert not consume_totp_counter(
            session, organization_id=org_id, user_id=user_id,
            matched_counter=1234, now=now + timedelta(seconds=1),
        )
        assert consume_totp_counter(
            session, organization_id=org_id, user_id=user_id,
            matched_counter=1235, now=now + timedelta(seconds=2),
        )
        session.commit()

    with factory() as session:
        credential = session.get(MfaCredential, (org_id, user_id))
        assert credential is not None
        assert credential.last_used_counter == 1235


@pytest.mark.parametrize("counter", [-1, True, 1.5])
def test_invalid_counter_is_rejected(database, counter):
    factory, org_id, user_id, now = database
    with factory() as session:
        with pytest.raises(ValueError):
            consume_totp_counter(
                session, organization_id=org_id, user_id=user_id,
                matched_counter=counter, now=now,
            )


def test_naive_timestamp_is_rejected(database):
    factory, org_id, user_id, _now = database
    with factory() as session:
        with pytest.raises(ValueError):
            consume_totp_counter(
                session, organization_id=org_id, user_id=user_id,
                matched_counter=1235, now=datetime(2026, 1, 1),
            )
