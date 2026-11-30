from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, MfaCredential, MfaRecoveryCode, Organization, User, UserRole
from app.mfa_recovery_store import issue_recovery_codes
from app.mfa_recovery_verify import verify_and_consume_recovery_code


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
        org = Organization(name="Recovery Verification Test")
        session.add(org)
        session.flush()
        user = User(
            organization_id=org.id,
            email="recovery.verify@example.com",
            full_name="Recovery Verification",
            password_hash="test-hash",
            role=UserRole.admin,
        )
        session.add(user)
        session.flush()
        session.add(
            MfaCredential(
                organization_id=org.id,
                user_id=user.id,
                encrypted_secret="v1.test.payload",
                enabled_at=datetime.now(timezone.utc),
                pending_expires_at=None,
                last_used_counter=1,
            )
        )
        session.commit()
        yield session, org, user
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_valid_recovery_code_is_consumed_once(database):
    session, org, user = database
    codes = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=2
    )
    session.commit()

    assert verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )
    session.commit()

    assert not verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )


def test_invalid_code_is_rejected_without_consuming_valid_codes(database):
    session, org, user = database
    codes = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=2
    )
    session.commit()

    assert not verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code="0" * 32,
        now=datetime.now(timezone.utc),
    )
    assert verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )


def test_recovery_code_is_tenant_and_user_scoped(database):
    session, org, user = database
    codes = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=1
    )
    session.commit()

    assert not verify_and_consume_recovery_code(
        session,
        organization_id=org.id + 1,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )
    assert not verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id + 1,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )
    assert verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )


def test_explicitly_consumed_code_is_not_considered(database):
    session, org, user = database
    codes = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=1
    )
    session.commit()
    assert verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )
    session.commit()
    assert not verify_and_consume_recovery_code(
        session,
        organization_id=org.id,
        user_id=user.id,
        presented_code=codes[0],
        now=datetime.now(timezone.utc),
    )


def test_naive_timestamp_is_rejected(database):
    session, org, user = database
    with pytest.raises(ValueError, match="timezone-aware"):
        verify_and_consume_recovery_code(
            session,
            organization_id=org.id,
            user_id=user.id,
            presented_code="A" * 32,
            now=datetime.now(),
        )
