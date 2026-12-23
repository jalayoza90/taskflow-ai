# TaskFlow AI

TaskFlow AI is an AI-powered project management SaaS application. This repository contains a React and TypeScript frontend and a versioned FastAPI backend. Product features and the OpenAI integration are intentionally out of scope for this phase.

## Repository layout

```text
frontend/                 React, TypeScript, Vite, and Tailwind application
backend/                  FastAPI application, SQLAlchemy setup, and Alembic migrations
docker-compose.yml        Local PostgreSQL service
```

The frontend separates providers, routing, layout, and feature pages. The backend separates API endpoints, configuration, database setup, schemas, and tests. Repositories and services are reserved for future domain work; no empty abstraction layers are wired into the app.

## Requirements

- Node.js 20.19+ or 22.12+ and npm
- Python 3.10+
- Docker with the Compose plugin, for local PostgreSQL

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite serves the app at `http://localhost:5173`. `npm run build` runs strict TypeScript project checks and creates a production bundle.

React Router owns the centralized routes. Redux Toolkit is configured for client state, and TanStack Query is configured for server state. Add actual slices and queries alongside future features.

## Backend and database

Copy `backend/.env.example` to `backend/.env` and set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `DATABASE_URL`. For example, set `DATABASE_URL` to `postgresql+psycopg://<your-user>:<your-password>@localhost:5432/<your-database>`. If port 5432 is already in use, set `POSTGRES_PORT=5433` and use port 5433 in `DATABASE_URL`. Keep real credential values in the ignored `.env` file.

From the repository root, start PostgreSQL:

```bash
docker compose --env-file backend/.env up -d postgres
```

Then start the API:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`. Its liveness endpoint is `GET /api/v1/health`; OpenAPI docs are at `/docs`.

Run migrations against the configured PostgreSQL database with:

```bash
cd backend
alembic upgrade head
```

The first migration is an empty baseline because no application tables exist yet. New ORM models belong under `app/models`; Alembic reads `Base.metadata` for future revisions.

## Tests

```bash
cd backend
pytest
```

The tests check the versioned health route and exercise SQLAlchemy session creation with in-memory SQLite. PostgreSQL-specific connectivity and migrations require the local Compose service to be running.

## Configuration and secrets

Pydantic Settings reads `backend/.env` and environment variables. Do not commit `.env` files, database credentials, or API keys. PostgreSQL data persists in the `taskflow_postgres_data` Docker volume.
