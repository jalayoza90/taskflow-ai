# TaskFlow AI

TaskFlow AI is an AI-powered project management SaaS application. This repository starts with independently configured frontend and backend applications; product features and the OpenAI integration will be added in later phases.

## Repository layout

```text
frontend/   React, TypeScript, and Vite application
backend/    FastAPI application and Python dependencies
```

### Initial files

- `frontend/package.json` declares the React runtime and Vite/TypeScript commands. `index.html`, `src/main.tsx`, `src/App.tsx`, and `src/style.css` provide the minimal browser entry point and starter page. `vite.config.ts` enables React; the TypeScript config files define strict app and build-tool checking.
- `backend/requirements.txt` lists the API server and planned development foundations (SQLAlchemy, Alembic, PostgreSQL driver, settings, and test tools). `app/main.py` defines the FastAPI app and health endpoint. `app/__init__.py` marks the Python package. `.env.example` documents the future local configuration location.
- The root `.gitignore` excludes local secrets, dependency installs, build output, Python environments, and caches.

## Requirements

- Node.js 20.19+ or 22.12+ and npm
- Python 3.10+

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite serves the app at `http://localhost:5173` by default.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API serves at `http://localhost:8000`; its health check is `GET /health` and the OpenAPI page is `/docs`.

## Configuration

Copy `backend/.env.example` to `backend/.env` when adding local configuration. Never commit `.env` files or credentials. PostgreSQL and Docker configuration will be added when the application needs persistent storage.
