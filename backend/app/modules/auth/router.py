"""HTTP routers for /auth/* and /me/* endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.rate_limit import rate_limit_auth_dependency
from app.modules.auth import repository as repo
from app.modules.auth import service
from app.modules.auth.deps import AuthContext, get_auth_context, get_current_user
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthResponse,
    ConsentRecordResponse,
    ConsentsUpdateRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    MessageResponse,
    ProfileResponse,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    SessionSummary,
    TwoFactorDisableRequest,
    TwoFactorSetupResponse,
    TwoFactorVerifyRequest,
    UserSummary,
    VerifyEmailRequest,
)

auth_router = APIRouter(prefix="/auth", tags=["auth"])
me_router = APIRouter(prefix="/me", tags=["me"])


def _set_auth_cookies(
    response: Response, *, access_token: str, refresh_token: str, csrf_token: str
) -> None:
    settings = get_settings()
    secure = settings.is_production
    domain = settings.COOKIE_DOMAIN
    response.set_cookie(
        key="cl_access",
        value=access_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=settings.SESSION_ACCESS_TTL_MIN * 60,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key="cl_refresh",
        value=refresh_token,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=settings.SESSION_REFRESH_TTL_DAYS * 86400,
        path="/api/v1/auth",
        domain=domain,
    )
    response.set_cookie(
        key="cl_csrf",
        value=csrf_token,
        httponly=False,
        secure=secure,
        samesite="lax",
        max_age=settings.SESSION_REFRESH_TTL_DAYS * 86400,
        path="/",
        domain=domain,
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    domain = settings.COOKIE_DOMAIN
    response.delete_cookie("cl_access", path="/", domain=domain)
    response.delete_cookie("cl_refresh", path="/api/v1/auth", domain=domain)
    response.delete_cookie("cl_csrf", path="/", domain=domain)


@auth_router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_auth_dependency)],
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> RegisterResponse:
    ip = request.client.host if request.client else None
    user = service.register_user(
        db,
        email=payload.email,
        password=payload.password,
        display_name=payload.display_name,
        ip=ip,
    )
    return RegisterResponse(
        user=UserSummary.model_validate(user),
        message="Account created. Please verify your email address.",
    )


@auth_router.post("/verify-email", response_model=UserSummary)
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> UserSummary:
    ip = request.client.host if request.client else None
    user = service.verify_email_token(db, token=payload.token, ip=ip)
    return UserSummary.model_validate(user)


@auth_router.post(
    "/resend-verification",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_auth_dependency)],
)
def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.resend_verification(db, email=payload.email, ip=ip)
    return MessageResponse(
        message="If that account exists and is unverified, a verification email has been sent."
    )


@auth_router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit_auth_dependency)],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    ip = request.client.host if request.client else None
    ua = request.headers.get("User-Agent")
    user, _session, access_token, raw_refresh, csrf_token = service.login_user(
        db,
        email=payload.email,
        password=payload.password,
        totp_code=payload.totp_code,
        recovery_code=payload.recovery_code,
        user_agent=ua,
        ip=ip,
    )
    _set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
    )
    return AuthResponse(
        user=UserSummary.model_validate(user),
        access_token=access_token,
        csrf_token=csrf_token,
    )


@auth_router.post("/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> AuthResponse:
    cookie_refresh = request.cookies.get("cl_refresh")
    if cookie_refresh:
        csrf_cookie = request.cookies.get("cl_csrf")
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            raise ForbiddenError("CSRF token missing or invalid.")
        raw_refresh = cookie_refresh
    elif payload and payload.refresh_token:
        raw_refresh = payload.refresh_token
    else:
        raise UnauthorizedError("Refresh token missing.")

    ip = request.client.host if request.client else None
    ua = request.headers.get("User-Agent")
    user, _session, access_token, new_refresh, csrf_token = service.refresh_user_session(
        db,
        raw_refresh=raw_refresh,
        user_agent=ua,
        ip=ip,
    )
    _set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=new_refresh,
        csrf_token=csrf_token,
    )
    return AuthResponse(
        user=UserSummary.model_validate(user),
        access_token=access_token,
        csrf_token=csrf_token,
    )


@auth_router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.logout_session(db, user_id=ctx.user.id, session_id=ctx.session_id, ip=ip)
    _clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")


@auth_router.post(
    "/forgot-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_auth_dependency)],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.request_password_reset(db, email=payload.email, ip=ip)
    return MessageResponse(
        message="If an account matches that email, a password reset link has been sent."
    )


@auth_router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_auth_dependency)],
)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.reset_password(db, token=payload.token, new_password=payload.new_password, ip=ip)
    return MessageResponse(message="Password updated. Please sign in with your new password.")


@auth_router.post("/2fa/enable", response_model=TwoFactorSetupResponse)
def enable_2fa(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TwoFactorSetupResponse:
    ip = request.client.host if request.client else None
    uri, qr_data_url, recovery_codes = service.setup_totp(db, user=user, ip=ip)
    return TwoFactorSetupResponse(
        otpauth_uri=uri,
        qr_data_url=qr_data_url,
        recovery_codes=recovery_codes,
    )


@auth_router.post("/2fa/verify", response_model=MessageResponse)
def verify_2fa(
    payload: TwoFactorVerifyRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.verify_and_enable_totp(db, user=user, code=payload.code, ip=ip)
    return MessageResponse(message="Two-factor authentication is now enabled.")


@auth_router.post("/2fa/disable", response_model=MessageResponse)
def disable_2fa(
    payload: TwoFactorDisableRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.disable_totp(db, user=user, password=payload.password, code=payload.code, ip=ip)
    return MessageResponse(message="Two-factor authentication has been disabled.")


@auth_router.get("/sessions", response_model=list[SessionSummary])
def list_sessions(
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> list[SessionSummary]:
    rows = repo.list_sessions_for_user(db, ctx.user.id)
    return [
        SessionSummary(
            id=row.id,
            user_agent=row.user_agent,
            created_at=row.created_at,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
            is_current=(row.id == ctx.session_id),
        )
        for row in rows
    ]


@auth_router.delete("/sessions/{session_id}", response_model=MessageResponse)
def revoke_session(
    session_id: str,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    service.revoke_session_by_id(db, user_id=ctx.user.id, session_id=session_id, ip=ip)
    return MessageResponse(message="Session revoked.")


@me_router.get("", response_model=MeResponse)
def get_me(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeResponse:
    profile = service.get_or_create_profile(db, user.id)
    return MeResponse(
        user=UserSummary.model_validate(user),
        profile=ProfileResponse.model_validate(profile),
    )


@me_router.patch("", response_model=ProfileResponse)
def patch_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    profile = service.update_profile(db, user.id, payload)
    return ProfileResponse.model_validate(profile)


@me_router.get("/consents", response_model=list[ConsentRecordResponse])
def get_consents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConsentRecordResponse]:
    rows = repo.list_consents_for_user(db, user.id)
    return [ConsentRecordResponse.model_validate(r) for r in rows]


@me_router.put("/consents", response_model=list[ConsentRecordResponse])
def put_consents(
    payload: ConsentsUpdateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConsentRecordResponse]:
    ip = request.client.host if request.client else None
    rows = service.update_consents(db, user_id=user.id, payload=payload, ip=ip)
    return [ConsentRecordResponse.model_validate(r) for r in rows]
