from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, MfaCredential, MfaRecoveryCode, Organization, User, UserRole
from app.mfa_recovery_store import issue_recovery_codes
from app.mfa_recovery import verify_recovery_code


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
        org = Organization(name="Recovery Issuance Test")
        session.add(org)
        session.flush()
        user = User(
            organization_id=org.id,
            email="recovery.issuance@example.com",
            full_name="Recovery Issuance",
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


def test_issue_persists_only_hashes_for_enabled_tenant_user(database):
    session, org, user = database
    codes = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=3
    )
    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == org.id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()

    assert len(codes) == 3
    assert len(rows) == 3
    assert all(code not in row.code_hash for code in codes for row in rows)
    assert all(
        sum(verify_recovery_code(code, row.code_hash) for row in rows) == 1
        for code in codes
    )


def test_reissue_invalidates_previous_codes(database):
    session, org, user = database
    previous = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=2
    )
    session.flush()

    current = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=2
    )
    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == org.id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()

    assert len(rows) == 2
    assert all(
        not any(verify_recovery_code(code, row.code_hash) for row in rows)
        for code in previous
    )
    assert all(
        sum(verify_recovery_code(code, row.code_hash) for row in rows) == 1
        for code in current
    )


def test_issuance_requires_enabled_mfa(database):
    session, org, user = database
    session.query(MfaCredential).filter_by(
        organization_id=org.id, user_id=user.id
    ).delete()
    session.commit()

    with pytest.raises(ValueError, match="MFA must be enabled"):
        issue_recovery_codes(
            session, organization_id=org.id, user_id=user.id
        )


def test_issuance_is_tenant_scoped(database):
    session, org, user = database
    with pytest.raises(ValueError, match="MFA must be enabled"):
        issue_recovery_codes(
            session,
            organization_id=org.id + 100,
            user_id=user.id,
        )


def test_invalid_count_does_not_replace_existing_codes(database):
    session, org, user = database
    existing = issue_recovery_codes(
        session, organization_id=org.id, user_id=user.id, count=2
    )
    session.flush()

    with pytest.raises(ValueError):
        issue_recovery_codes(
            session, organization_id=org.id, user_id=user.id, count=0
        )

    rows = session.scalars(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.organization_id == org.id,
            MfaRecoveryCode.user_id == user.id,
        )
    ).all()
    assert len(rows) == 2
    assert all(
        sum(verify_recovery_code(code, row.code_hash) for row in rows) == 1
        for code in existing
    )
