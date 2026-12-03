from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AuthSession, Organization, User
from app.schemas import AuthSessionRead, CurrentUserRead, PasswordChange


def revoke_active_auth_sessions(
    session: Session, user: User, now: datetime | None = None
) -> int:
    """Mark every active persisted session for this tenant-scoped user as revoked."""
    revoked_at = now or datetime.now(timezone.utc)
    return session.query(AuthSession).filter(
        AuthSession.organization_id == user.organization_id,
        AuthSession.user_id == user.id,
        AuthSession.revoked_at.is_(None),
    ).update({AuthSession.revoked_at: revoked_at}, synchronize_session=False)


def create_auth_session_router(
    *,
    session_dependency: Callable,
    current_user_dependency: Callable,
    password_hasher: object,
    audit_recorder_provider: Callable[[], Callable],
) -> APIRouter:
    router = APIRouter()

    @router.post("/api/v1/auth/change-password", tags=["authentication"])
    def change_password(
        payload: PasswordChange,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        if not password_hasher.verify(payload.current_password, user.password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        try:
            user.password_hash = password_hasher.hash(payload.new_password)
            user.token_version += 1
            revoke_active_auth_sessions(session, user)
            audit_recorder_provider()(session, user, "user.password_changed", "user", user.id)
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="Password change conflicts with current account records",
            )
        return {"status": "password_updated"}

    @router.get(
        "/api/v1/auth/sessions",
        response_model=list[AuthSessionRead],
        tags=["authentication"],
    )
    def list_auth_sessions(
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        return list(session.scalars(
            select(AuthSession)
            .where(
                AuthSession.user_id == user.id,
                AuthSession.organization_id == user.organization_id,
            )
            .order_by(AuthSession.created_at.desc())
        ).all())

    @router.delete("/api/v1/auth/sessions/{session_id}", tags=["authentication"])
    def revoke_auth_session(
        session_id: str,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        auth_session = session.scalar(select(AuthSession).where(
            AuthSession.id == session_id,
            AuthSession.user_id == user.id,
            AuthSession.organization_id == user.organization_id,
        ))
        if auth_session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if auth_session.revoked_at is None:
            auth_session.revoked_at = datetime.now(timezone.utc)
            try:
                audit_recorder_provider()(
                    session, user, "auth_session.revoked", "auth_session", auth_session.id
                )
                session.commit()
            except IntegrityError:
                session.rollback()
                raise HTTPException(
                    status_code=409,
                    detail="Session revocation conflicts with current records",
                )
        return {"status": "revoked"}

    @router.post("/api/v1/auth/logout", tags=["authentication"])
    def logout(
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        """Revoke only the authenticated browser session."""
        session_id = getattr(user, "current_auth_session_id", None)
        if session_id is None:
            user.token_version += 1
            action = "user.logged_out"
            entity_type = "user"
            entity_id = user.id
        else:
            auth_session = session.scalar(select(AuthSession).where(
                AuthSession.id == session_id,
                AuthSession.user_id == user.id,
                AuthSession.organization_id == user.organization_id,
            ))
            if auth_session is None:
                raise HTTPException(
                    status_code=401,
                    detail="Invalid or expired authentication token",
                )
            auth_session.revoked_at = datetime.now(timezone.utc)
            action = "auth_session.logged_out"
            entity_type = "auth_session"
            entity_id = session_id
        try:
            audit_recorder_provider()(session, user, action, entity_type, entity_id)
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=409, detail="Logout conflicts with current account records"
            )
        return {
            "status": "logged_out",
            "revoked_sessions": "current" if session_id else "all",
        }

    @router.post("/api/v1/auth/logout-all", tags=["authentication"])
    def logout_all(
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        """Revoke every session and invalidate legacy access tokens for the account."""
        now = datetime.now(timezone.utc)
        user.token_version += 1
        session.query(AuthSession).filter(
            AuthSession.user_id == user.id,
            AuthSession.organization_id == user.organization_id,
            AuthSession.revoked_at.is_(None),
        ).update({AuthSession.revoked_at: now}, synchronize_session=False)
        try:
            audit_recorder_provider()(session, user, "user.logged_out_all", "user", user.id)
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(
                status_code=409, detail="Logout conflicts with current account records"
            )
        return {"status": "logged_out", "revoked_sessions": "all"}

    @router.get(
        "/api/v1/auth/me",
        response_model=CurrentUserRead,
        tags=["authentication"],
    )
    def get_me(
        user: User = Depends(current_user_dependency),
        session: Session = Depends(session_dependency),
    ):
        organization = session.get(Organization, user.organization_id)
        return CurrentUserRead(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            organization_id=user.organization_id,
            created_at=user.created_at,
            version=user.version,
            organization_name=organization.name if organization else "",
        )

    return router
