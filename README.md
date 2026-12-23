# TaskFlow AI

TaskFlow AI is an AI-powered project management SaaS application. The repository now includes the initial application architecture and a complete first-party account and organization authentication flow. Project and task management features remain out of scope.

## Requirements

- Node.js 20.19+ or 22.12+ and npm
- Python 3.10+
- Docker with the Compose plugin

## Local configuration

Copy `backend/.env.example` to `backend/.env` and set a random `JWT_SECRET_KEY` of at least 32 characters, PostgreSQL credentials, and `DATABASE_URL`. Keep real credentials in ignored `.env` files. For local development, leave `COOKIE_SECURE=false`; set it to `true` behind HTTPS in a deployed environment.

Copy `frontend/.env.example` to `frontend/.env.local` if the API is not at `http://localhost:8000/api/v1`.

Start the local database and development mailbox from the repository root:

```bash
docker compose --env-file backend/.env up -d postgres mailpit
```

Mailpit’s local inbox UI is at `http://localhost:8025`. The backend sends reset instructions to this local SMTP adapter. It does not claim to send external email.

## Run the applications

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:5173`; the API runs at `http://localhost:8000`. The API docs are at `/docs`.

## Authentication API

All routes are under `/api/v1`.

| Method | Route | Purpose |
| --- | --- | --- |
| POST | `/auth/register` | Register a user and owner organization in one transaction |
| POST | `/auth/login` | Sign in with email and password |
| POST | `/auth/refresh` | Rotate the refresh cookie and return a new access token |
| POST | `/auth/logout` | Revoke the current refresh token and clear auth cookies |
| GET | `/auth/me` | Return the authenticated user and organizations |
| POST | `/auth/password/change` | Change password after verifying the current password |
| POST | `/auth/password/forgot` | Start a password reset through the configured dev mailbox |
| POST | `/auth/password/reset` | Consume a one-time reset token and change password |
| GET | `/organizations/{organization_id}` | Read an organization after membership verification |
| GET | `/organizations/{organization_id}/members` | List members as an OWNER or ADMIN |

Access tokens are short-lived bearer JWTs held only in frontend memory. Rotating refresh tokens are opaque, stored as SHA-256 hashes, and sent only in HttpOnly, SameSite cookies. Refresh and logout require a matching CSRF cookie/header and an allowed origin. Argon2 hashes protect passwords. Password reset tokens are single-use, expire after 30 minutes, and are stored only as hashes.

## Tests and checks

```bash
cd backend && pytest
cd frontend && npm test && npm run build
cd backend && alembic upgrade head && alembic check
```

Backend integration tests use in-memory SQLite; the migrations and PostgreSQL driver are configured for local PostgreSQL. Frontend tests cover auth form validation, Redux auth state, protected routes, and logout.

## Database schema

- `users`: normalized unique email, Argon2 password hash, account status, and access-token version.
- `organizations`: owner reference and UTC creation time.
- `organization_members`: user/organization composite key and `OWNER`, `ADMIN`, or `MEMBER` role.
- `refresh_tokens`: token hash, rotation family, replacement link, expiration, and revocation time.
- `password_reset_tokens`: token hash, expiration, and one-time-use time.

User and organization membership dependencies verify membership on every organization request. Client-supplied organization IDs are not trusted on their own.

## Security notes and limitations

Configure HTTPS and `COOKIE_SECURE=true` outside local development. The email adapter is for local development through Mailpit; production email delivery, rate limiting, account verification, and expired-token cleanup are not implemented yet. Logout revokes refresh tokens immediately; already-issued access tokens remain valid until their short expiration unless the password is changed or reset.
