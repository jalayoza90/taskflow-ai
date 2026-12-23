import logging
import smtplib
import secrets
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUserDep, SessionDep, SettingsDep
from app.core.config import Settings
from app.core.exceptions import AuthenticationFailed, DuplicateEmail, InvalidResetToken, PasswordPolicyError
from app.core.security import create_access_token, hash_token
from app.models import OrganizationMember, User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    CurrentUserResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    OrganizationSummary,
    RegistrationRequest,
    ResetPasswordRequest,
    UserSummary,
)
from app.services.auth import AuthenticationService
from app.services.email import send_password_reset_email

router = APIRouter(prefix="/auth", tags=["authentication"])
logger = logging.getLogger(__name__)
REFRESH_COOKIE = "taskflow_refresh"
CSRF_COOKIE = "taskflow_csrf"
CSRF_HEADER = "X-CSRF-Token"


def _service(session: Session, settings: Settings) -> AuthenticationService:
    return AuthenticationService(session, settings)


def _set_auth_cookies(response: Response, raw_refresh: str, settings: Settings) -> None:
    csrf_token = secrets.token_urlsafe(32)
    max_age = settings.refresh_token_expire_days * 24 * 60 * 60
    response.set_cookie(
        REFRESH_COOKIE,
        raw_refresh,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/api/v1/auth",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth", secure=settings.cookie_secure, httponly=True, samesite="strict")
    response.delete_cookie(CSRF_COOKIE, path="/", secure=settings.cookie_secure, samesite="strict")


def _require_csrf(request: Request, settings: Settings) -> str:
    cookie_value = request.cookies.get(CSRF_COOKIE, "")
    header_value = request.headers.get(CSRF_HEADER, "")
    origin = request.headers.get("origin", "").rstrip("/")
    allowed_origins = {value.rstrip("/") for value in settings.frontend_origins}
    if (
        not cookie_value
        or not header_value
        or not secrets.compare_digest(cookie_value, header_value)
        or origin not in allowed_origins
    ):
        raise HTTPException(status_code=403, detail="CSRF validation failed.")
    return cookie_value


def _auth_response(user: User, settings: Settings) -> AuthResponse:
    return AuthResponse(access_token=create_access_token(user, settings), user=UserSummary.model_validate(user))


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegistrationRequest,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> AuthResponse:
    try:
        user, refresh_token = _service(session, settings).register(
            str(payload.email), payload.password.get_secret_value(), payload.organization_name
        )
    except DuplicateEmail:
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from None
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    _set_auth_cookies(response, refresh_token, settings)
    return _auth_response(user, settings)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> AuthResponse:
    try:
        user, refresh_token = _service(session, settings).login(
            str(payload.email), payload.password.get_secret_value()
        )
    except AuthenticationFailed:
        raise HTTPException(status_code=401, detail="Invalid email or password.") from None
    _set_auth_cookies(response, refresh_token, settings)
    return _auth_response(user, settings)


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
) -> AuthResponse | Response:
    raw_token = request.cookies.get(REFRESH_COOKIE)
    if not raw_token:
        raise HTTPException(status_code=401, detail="Refresh token is missing.")
    _require_csrf(request, settings)
    try:
        user, replacement = _service(session, settings).rotate_refresh(raw_token)
    except AuthenticationFailed:
        failure = JSONResponse(status_code=401, content={"detail": "Refresh token is invalid or revoked."})
        _clear_auth_cookies(failure, settings)
        return failure
    _set_auth_cookies(response, replacement, settings)
    return _auth_response(user, settings)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, session: SessionDep, settings: SettingsDep) -> Response:
    raw_token = request.cookies.get(REFRESH_COOKIE)
    if raw_token:
        _require_csrf(request, settings)
    _service(session, settings).revoke_refresh(raw_token)
    _clear_auth_cookies(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=CurrentUserResponse)
def current_user(current_user: CurrentUserDep, session: SessionDep) -> CurrentUserResponse:
    memberships = session.scalars(
        select(OrganizationMember).where(OrganizationMember.user_id == current_user.id)
    ).all()
    organizations = [
        OrganizationSummary(
            id=membership.organization.id,
            name=membership.organization.name,
            role=membership.role,
        )
        for membership in memberships
    ]
    return CurrentUserResponse.model_validate({**current_user.__dict__, "organizations": organizations})


@router.post("/password/change", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: CurrentUserDep,
    session: SessionDep,
    settings: SettingsDep,
) -> MessageResponse:
    try:
        _service(session, settings).change_password(
            current_user, payload.current_password.get_secret_value(), payload.new_password.get_secret_value()
        )
    except AuthenticationFailed:
        raise HTTPException(status_code=400, detail="Current password is incorrect.") from None
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return MessageResponse(message="Password updated. Please sign in again on other devices.")


@router.post("/password/forgot", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: ForgotPasswordRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> MessageResponse:
    issued = _service(session, settings).create_reset_token(str(payload.email))
    if issued is not None:
        email, token = issued
        try:
            send_password_reset_email(settings, email, token)
        except (OSError, TimeoutError, smtplib.SMTPException) as exc:
            # Do not include mailbox addresses, reset URLs, or tokens in logs.
            logger.warning("Development email adapter could not deliver a password reset message (%s).", type(exc).__name__)
    return MessageResponse(
        message="Request accepted. Existing accounts use the configured development email mailbox when available."
    )


@router.post("/password/reset", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> MessageResponse:
    try:
        _service(session, settings).reset_password(
            payload.token, payload.new_password.get_secret_value()
        )
    except InvalidResetToken:
        raise HTTPException(status_code=400, detail="Reset token is invalid or expired.") from None
    except PasswordPolicyError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return MessageResponse(message="Password reset. You can now sign in with your new password.")
