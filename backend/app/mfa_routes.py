from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.models import User
from app.mfa_rate_limiter import AccountMfaRateLimiter
from app.schemas import (
    MfaChallengeVerify,
    MfaDisable,
    MfaEnrollmentConfirm,
    MfaEnrollmentStart,
    MfaRecoveryRegenerate,
    TokenRead,
)


def create_mfa_router(
    *,
    session_dependency: Callable,
    current_user_dependency: Callable,
    rate_limiter_provider: Callable[[], AccountMfaRateLimiter],
    audit_recorder_provider: Callable,
    token_issuer_provider: Callable,
    token_lifetime_provider: Callable,
) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/api/v1/auth/mfa/challenge/verify",
        response_model=TokenRead,
        tags=["authentication"],
    )
    def verify_mfa_login_challenge(
        payload: MfaChallengeVerify,
        session: Session = Depends(session_dependency),
    ):
        from app.mfa_login import verify_login_challenge

        return verify_login_challenge(
            session,
            challenge_token=payload.challenge_token,
            presented_code=payload.code,
            now=datetime.now(timezone.utc),
            rate_limiter=rate_limiter_provider(),
            audit_recorder=audit_recorder_provider(),
            token_issuer=token_issuer_provider(),
            token_lifetime_minutes=token_lifetime_provider(),
        )

    @router.get("/api/v1/auth/mfa/status", tags=["authentication", "mfa"])
    def get_mfa_status(
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        from app.mfa_enrollment import get_mfa_status as read_mfa_status

        return read_mfa_status(session, user=user)

    @router.post("/api/v1/auth/mfa/enrollment", tags=["authentication", "mfa"])
    def start_mfa_enrollment(
        payload: MfaEnrollmentStart,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        from app.mfa_enrollment import start_enrollment

        return start_enrollment(
            session,
            user=user,
            current_password=payload.current_password,
            now=datetime.now(timezone.utc),
            rate_limiter=rate_limiter_provider(),
            audit_recorder=audit_recorder_provider(),
        )

    @router.post("/api/v1/auth/mfa/enrollment/confirm", tags=["authentication", "mfa"])
    def confirm_mfa_enrollment(
        payload: MfaEnrollmentConfirm,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        from app.mfa_enrollment import confirm_enrollment

        return confirm_enrollment(
            session,
            user=user,
            code=payload.code,
            now=datetime.now(timezone.utc),
            rate_limiter=rate_limiter_provider(),
            audit_recorder=audit_recorder_provider(),
        )

    @router.post("/api/v1/auth/mfa/disable", tags=["authentication", "mfa"])
    def disable_mfa(
        payload: MfaDisable,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        from app.mfa_enrollment import disable_mfa as disable_mfa_factor

        return disable_mfa_factor(
            session,
            user=user,
            current_password=payload.current_password,
            code=payload.code,
            now=datetime.now(timezone.utc),
            rate_limiter=rate_limiter_provider(),
            audit_recorder=audit_recorder_provider(),
        )

    @router.post(
        "/api/v1/auth/mfa/recovery-codes/regenerate",
        tags=["authentication", "mfa"],
    )
    def regenerate_mfa_recovery_codes(
        payload: MfaRecoveryRegenerate,
        session: Session = Depends(session_dependency),
        user: User = Depends(current_user_dependency),
    ):
        from app.mfa_enrollment import regenerate_recovery_codes

        return regenerate_recovery_codes(
            session,
            user=user,
            current_password=payload.current_password,
            code=payload.code,
            now=datetime.now(timezone.utc),
            rate_limiter=rate_limiter_provider(),
            audit_recorder=audit_recorder_provider(),
        )

    return router
