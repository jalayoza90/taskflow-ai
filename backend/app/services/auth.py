from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AuthenticationFailed, DuplicateEmail, InvalidResetToken, PasswordPolicyError
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    hash_password,
    hash_token,
    normalize_email,
    verify_password,
)
from app.models import Organization, OrganizationMember, OrganizationRole, PasswordResetToken, RefreshToken, User
from app.repositories.auth import AuthRepository

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


def validate_password(password: str) -> None:
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise PasswordPolicyError("Password must be between 12 and 128 characters.")


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class AuthenticationService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.repository = AuthRepository(session)

    def register(self, email: str, password: str, organization_name: str) -> tuple[User, str]:
        validate_password(password)
        normalized_email = normalize_email(email)
        if self.repository.user_by_email(normalized_email) is not None:
            raise DuplicateEmail

        user = User(email=normalized_email, password_hash=hash_password(password))
        organization = Organization(name=organization_name.strip(), owner=user)
        membership = OrganizationMember(organization=organization, user=user, role=OrganizationRole.OWNER)
        self.session.add_all([user, organization, membership])
        try:
            self.session.flush()
            raw_refresh, stored_refresh = create_refresh_token(user, self.settings)
            self.session.add(stored_refresh)
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            if self.repository.user_by_email(normalized_email) is not None:
                raise DuplicateEmail from exc
            raise
        self.session.refresh(user)
        return user, raw_refresh

    def login(self, email: str, password: str) -> tuple[User, str]:
        user = self.repository.user_by_email(normalize_email(email))
        if user is None or not verify_password(password, user.password_hash) or not user.is_active:
            raise AuthenticationFailed
        raw_refresh, stored_refresh = create_refresh_token(user, self.settings)
        self.session.add(stored_refresh)
        self.session.commit()
        return user, raw_refresh

    def access_token(self, user: User) -> str:
        return create_access_token(user, self.settings)

    def rotate_refresh(self, raw_token: str) -> tuple[User, str]:
        current = self.repository.refresh_token(hash_token(raw_token), for_update=True)
        if current is None:
            raise AuthenticationFailed
        if current.revoked_at is not None:
            self.repository.revoke_refresh_family(current.family_id, datetime.now(timezone.utc))
            self.session.commit()
            raise AuthenticationFailed
        if _as_utc(current.expires_at) <= datetime.now(timezone.utc):
            current.revoked_at = datetime.now(timezone.utc)
            self.session.commit()
            raise AuthenticationFailed

        user = self.session.get(User, current.user_id)
        if user is None or not user.is_active:
            current.revoked_at = datetime.now(timezone.utc)
            self.session.commit()
            raise AuthenticationFailed

        raw_replacement, replacement = create_refresh_token(user, self.settings, current.family_id)
        self.session.add(replacement)
        self.session.flush()
        current.revoked_at = datetime.now(timezone.utc)
        current.replaced_by_id = replacement.id
        self.session.commit()
        return user, raw_replacement

    def revoke_refresh(self, raw_token: str | None) -> None:
        if raw_token is None:
            return
        token = self.repository.refresh_token(hash_token(raw_token))
        if token is not None and token.revoked_at is None:
            token.revoked_at = datetime.now(timezone.utc)
            self.session.commit()

    def change_password(self, user: User, current_password: str, new_password: str) -> None:
        validate_password(new_password)
        if not verify_password(current_password, user.password_hash):
            raise AuthenticationFailed
        user.password_hash = hash_password(new_password)
        user.token_version += 1
        self.repository.revoke_user_refresh_tokens(user.id, datetime.now(timezone.utc))
        self.session.commit()

    def create_reset_token(self, email: str) -> tuple[str, str] | None:
        user = self.repository.user_by_email(normalize_email(email))
        if user is None or not user.is_active:
            return None
        raw_token, expires_at = create_password_reset_token(self.settings)
        now = datetime.now(timezone.utc)
        self.repository.revoke_open_reset_tokens(user.id, now)
        self.session.add(
            PasswordResetToken(user_id=user.id, token_hash=hash_token(raw_token), expires_at=expires_at)
        )
        self.session.commit()
        return user.email, raw_token

    def reset_password(self, raw_token: str, new_password: str) -> None:
        validate_password(new_password)
        token = self.repository.password_reset_token(hash_token(raw_token))
        if (
            token is None
            or token.used_at is not None
            or _as_utc(token.expires_at) <= datetime.now(timezone.utc)
        ):
            raise InvalidResetToken
        user = self.session.get(User, token.user_id)
        if user is None or not user.is_active:
            raise InvalidResetToken
        token.used_at = datetime.now(timezone.utc)
        user.password_hash = hash_password(new_password)
        user.token_version += 1
        self.repository.revoke_user_refresh_tokens(user.id, datetime.now(timezone.utc))
        self.session.commit()
