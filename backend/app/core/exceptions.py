import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AuthenticationFailed(Exception):
    """A login or token validation operation failed."""


class DuplicateEmail(Exception):
    """A normalized email address is already registered."""


class InvalidResetToken(Exception):
    """A password reset token is invalid, expired, or consumed."""


class PasswordPolicyError(Exception):
    """A password does not meet the application policy."""


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error for %s", request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred."},
        )
