from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import OrganizationMember, PasswordResetToken, RefreshToken, User


class AuthRepository:
    """Persistence operations used by authentication services."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def refresh_token(self, token_hash: str, *, for_update: bool = False) -> RefreshToken | None:
        query = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        if for_update:
            query = query.with_for_update()
        return self.session.scalar(query)

    def password_reset_token(self, token_hash: str) -> PasswordResetToken | None:
        return self.session.scalar(
            select(PasswordResetToken)
            .where(PasswordResetToken.token_hash == token_hash)
            .with_for_update()
        )

    def revoke_refresh_family(self, family_id: UUID, revoked_at: datetime) -> None:
        self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )

    def revoke_user_refresh_tokens(self, user_id: UUID, revoked_at: datetime) -> None:
        self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=revoked_at)
        )

    def revoke_open_reset_tokens(self, user_id: UUID, revoked_at: datetime) -> None:
        self.session.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
            .values(used_at=revoked_at)
        )

    def membership(self, user_id: UUID, organization_id: UUID) -> OrganizationMember | None:
        return self.session.scalar(
            select(OrganizationMember).where(
                OrganizationMember.user_id == user_id,
                OrganizationMember.organization_id == organization_id,
            )
        )

    def memberships_for_user(self, user_id: UUID) -> list[OrganizationMember]:
        return list(
            self.session.scalars(select(OrganizationMember).where(OrganizationMember.user_id == user_id)).all()
        )

    def members_with_email(self, organization_id: UUID) -> list[tuple[OrganizationMember, str]]:
        return list(
            self.session.execute(
                select(OrganizationMember, User.email)
                .join(User, User.id == OrganizationMember.user_id)
                .where(OrganizationMember.organization_id == organization_id)
            ).all()
        )


def get_membership(session: Session, user_id: UUID, organization_id: UUID) -> OrganizationMember | None:
    return AuthRepository(session).membership(user_id, organization_id)
