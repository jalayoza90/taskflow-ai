from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings

from app.core.security import hash_token
from app.models import OrganizationMember, OrganizationRole, PasswordResetToken, RefreshToken, User

ORIGIN = {"Origin": "http://localhost:5173"}


def register(client: TestClient, email: str = "owner@example.com") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "correct horse battery staple",
            "organization_name": "Example Studio",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def test_health_endpoint_is_preserved(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_registration_creates_user_owner_and_organization_in_one_flow(
    client: TestClient, test_session_factory: sessionmaker[Session]
) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "  OWNER@example.com ",
            "password": "correct horse battery staple",
            "organization_name": "Example Studio",
        },
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "owner@example.com"
    assert response.cookies.get("taskflow_refresh")
    assert response.cookies.get("taskflow_csrf")
    assert "httponly" in response.headers["set-cookie"].lower()
    with test_session_factory() as session:
        user = session.scalar(select(User).where(User.email == "owner@example.com"))
        assert user is not None
        assert user.password_hash != "correct horse battery staple"
        assert user.password_hash.startswith("$argon2id$")
        membership = session.scalar(select(OrganizationMember).where(OrganizationMember.user_id == user.id))
        assert membership is not None and membership.role == OrganizationRole.OWNER


def test_registration_rejects_duplicate_email(client: TestClient) -> None:
    register(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "OWNER@example.com", "password": "correct horse battery staple", "organization_name": "Other"},
    )
    assert response.status_code == 409


def test_login_success_invalid_credentials_and_access_validation(client: TestClient) -> None:
    register(client)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "correct horse battery staple"},
    )
    assert login.status_code == 200
    access_token = login.json()["access_token"]
    assert client.get("/api/v1/auth/me", headers=auth_headers(access_token)).status_code == 200

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong password value"},
    )
    assert bad_login.status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth_headers("not-a-jwt")).status_code == 401


def test_refresh_rotation_and_logout_revocation(
    client: TestClient, test_session_factory: sessionmaker[Session]
) -> None:
    register(client)
    old_raw_token = client.cookies.get("taskflow_refresh")
    csrf = client.cookies.get("taskflow_csrf")
    assert old_raw_token and csrf

    rotated = client.post("/api/v1/auth/refresh", headers={**ORIGIN, "X-CSRF-Token": csrf}, json={})
    assert rotated.status_code == 200
    new_raw_token = client.cookies.get("taskflow_refresh")
    assert new_raw_token and new_raw_token != old_raw_token
    with test_session_factory() as session:
        old = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(old_raw_token)))
        new = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(new_raw_token)))
        assert old is not None and old.revoked_at is not None
        assert new is not None and new.revoked_at is None

    new_csrf = client.cookies.get("taskflow_csrf")
    logout = client.post("/api/v1/auth/logout", headers={**ORIGIN, "X-CSRF-Token": new_csrf}, json={})
    assert logout.status_code == 204
    with test_session_factory() as session:
        new = session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(new_raw_token)))
        assert new is not None and new.revoked_at is not None
    failed_refresh = client.post("/api/v1/auth/refresh", headers=ORIGIN, json={})
    assert failed_refresh.status_code == 401


def test_refresh_token_reuse_revokes_the_token_family(
    client: TestClient, test_session_factory: sessionmaker[Session]
) -> None:
    register(client)
    old_raw_token = client.cookies.get("taskflow_refresh")
    csrf = client.cookies.get("taskflow_csrf")
    assert old_raw_token and csrf
    rotated = client.post("/api/v1/auth/refresh", headers={**ORIGIN, "X-CSRF-Token": csrf}, json={})
    assert rotated.status_code == 200
    replacement = client.cookies.get("taskflow_refresh")
    assert replacement

    client.cookies.set("taskflow_refresh", old_raw_token, path="/api/v1/auth")
    replay = client.post(
        "/api/v1/auth/refresh",
        headers={**ORIGIN, "X-CSRF-Token": client.cookies.get("taskflow_csrf")},
        json={},
    )
    assert replay.status_code == 401
    with test_session_factory() as session:
        family = session.scalars(select(RefreshToken)).all()
        assert len(family) == 2
        assert all(token.revoked_at is not None for token in family)


def test_password_reset_token_is_single_use_and_revokes_access(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    test_session_factory: sessionmaker[Session],
) -> None:
    auth = register(client)
    delivered: dict[str, str] = {}

    def capture_email(settings: Settings, email: str, token: str) -> None:
        delivered["email"] = email
        delivered["token"] = token

    monkeypatch.setattr("app.api.v1.endpoints.auth.send_password_reset_email", capture_email)
    forgot = client.post("/api/v1/auth/password/forgot", json={"email": "owner@example.com"})
    assert forgot.status_code == 202
    assert delivered["email"] == "owner@example.com"
    with test_session_factory() as session:
        stored_token = session.scalar(select(PasswordResetToken))
        assert stored_token is not None
        assert stored_token.token_hash == hash_token(delivered["token"])
        assert stored_token.token_hash != delivered["token"]
    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": delivered["token"], "new_password": "new secure password 123"},
    )
    assert reset.status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth_headers(auth["access_token"])).status_code == 401
    replay = client.post(
        "/api/v1/auth/password/reset",
        json={"token": delivered["token"], "new_password": "another secure password 123"},
    )
    assert replay.status_code == 400
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "new secure password 123"},
    )
    assert login.status_code == 200


def test_organization_isolation_and_role_permissions(
    client: TestClient, test_session_factory: sessionmaker[Session]
) -> None:
    owner = register(client, "owner@example.com")
    organization_id = client.get("/api/v1/auth/me", headers=auth_headers(owner["access_token"])).json()["organizations"][0]["id"]
    member = register(client, "member@example.com")
    assert client.get(
        f"/api/v1/organizations/{organization_id}", headers=auth_headers(owner["access_token"])
    ).status_code == 200
    assert client.get(
        f"/api/v1/organizations/{organization_id}", headers=auth_headers(member["access_token"])
    ).status_code == 404
    assert client.get(
        f"/api/v1/organizations/{organization_id}/members", headers=auth_headers(owner["access_token"])
    ).status_code == 200

    with test_session_factory() as session:
        membership = session.scalar(
            select(OrganizationMember).where(OrganizationMember.organization_id == UUID(organization_id))
        )
        assert membership is not None
        membership.role = OrganizationRole.MEMBER
        session.commit()
    forbidden = client.get(
        f"/api/v1/organizations/{organization_id}/members", headers=auth_headers(owner["access_token"])
    )
    assert forbidden.status_code == 403


def test_password_change_requires_current_password(client: TestClient) -> None:
    response = register(client)
    changed = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(response["access_token"]),
        json={"current_password": "wrong password value", "new_password": "new secure password 123"},
    )
    assert changed.status_code == 400


def test_password_change_revokes_existing_access_tokens(client: TestClient) -> None:
    response = register(client)
    changed = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(response["access_token"]),
        json={"current_password": "correct horse battery staple", "new_password": "new secure password 123"},
    )
    assert changed.status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth_headers(response["access_token"])).status_code == 401
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "new secure password 123"},
    )
    assert new_login.status_code == 200
