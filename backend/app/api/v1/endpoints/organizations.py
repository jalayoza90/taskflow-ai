from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentMembershipDep, CurrentOrganizationDep, SessionDep, require_organization_role
from app.models import OrganizationMember, OrganizationRole
from app.repositories.auth import AuthRepository
from app.schemas.auth import OrganizationMemberResponse, OrganizationResponse

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("/{organization_id}", response_model=OrganizationResponse)
def get_organization(
    organization: CurrentOrganizationDep,
    membership: CurrentMembershipDep,
) -> OrganizationResponse:
    return OrganizationResponse(id=organization.id, name=organization.name, role=membership.role)


@router.get("/{organization_id}/members", response_model=list[OrganizationMemberResponse])
def list_organization_members(
    organization: CurrentOrganizationDep,
    session: SessionDep,
    _membership: OrganizationMember = Depends(
        require_organization_role(OrganizationRole.OWNER, OrganizationRole.ADMIN)
    ),
) -> list[OrganizationMemberResponse]:
    rows = AuthRepository(session).members_with_email(organization.id)
    return [
        OrganizationMemberResponse(user_id=member.user_id, email=email, role=member.role)
        for member, email in rows
    ]
