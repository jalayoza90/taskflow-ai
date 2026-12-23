from collections.abc import Callable
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import Organization, OrganizationMember, OrganizationRole, User
from app.repositories.auth import get_membership

bearer_scheme = HTTPBearer(auto_error=False)
SessionDep = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        claims = decode_access_token(credentials.credentials, settings)
        user_id = UUID(str(claims["sub"]))
        token_version = int(claims["ver"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise unauthorized from None
    user = session.get(User, user_id)
    if user is None or not user.is_active or user.token_version != token_version:
        raise unauthorized
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_current_organization(
    organization_id: UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Organization:
    membership = get_membership(session, current_user.id, organization_id)
    if membership is None:
        raise HTTPException(status_code=404, detail="Organization not found.")
    organization = session.get(Organization, organization_id)
    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found.")
    return organization


CurrentOrganizationDep = Annotated[Organization, Depends(get_current_organization)]


def get_current_membership(
    organization: CurrentOrganizationDep,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> OrganizationMember:
    membership = get_membership(session, current_user.id, organization.id)
    if membership is None:
        raise HTTPException(status_code=404, detail="Organization not found.")
    return membership


CurrentMembershipDep = Annotated[OrganizationMember, Depends(get_current_membership)]


def require_organization_role(*roles: OrganizationRole) -> Callable[..., OrganizationMember]:
    def dependency(membership: Annotated[OrganizationMember, Depends(get_current_membership)]) -> OrganizationMember:
        if membership.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission for this organization action.")
        return membership

    return dependency
