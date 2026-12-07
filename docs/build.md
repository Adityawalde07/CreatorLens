# CreatorLens AI: Build Guide

How to set up, run, test and build the project locally and in CI.

## 1. Prerequisites

| Tool | Version |
|---|---|
| Python | 3.12 |
| Node.js | current LTS |
| Docker and Docker Compose | recent stable |
| Git | any recent |
| PostgreSQL 16 with pgvector and Redis 7 | provided by Docker Compose |

## 2. First-time setup

```bash
git clone <your-repo-url> creatorlens && cd creatorlens
cp .env.example .env            # then fill values: see environment.md
docker compose up -d db redis  # PostgreSQL (pgvector) and Redis
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head             # create tables and RLS policies
python -m app.scripts.seed_demo  # optional: demo data, flagged as demo
uvicorn app.main:app --reload --port 8000
```

In two more terminals (same virtual environment):

```bash
celery -A app.worker worker -l info
celery -A app.worker beat -l info
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

Set `VITE_API_BASE_URL=http://localhost:8000/api/v1` in `frontend/.env.local`.

### Everything in Docker

```bash
docker compose up --build        # api, worker, beat, db, redis, frontend
```

## 3. Dependencies

**Backend (`requirements.txt`)**: fastapi, uvicorn[standard], sqlalchemy, alembic, psycopg[binary], pydantic-settings, argon2-cffi, pyjwt, cryptography, httpx, authlib, celery, redis, pandas, numpy, scikit-learn, xgboost, statsmodels, shap, matplotlib, pillow, opencv-python-headless, sentence-transformers, pgvector, reportlab, pyotp, slowapi, structlog, sentry-sdk. Add the LLM provider's official SDK.

**Dev (`requirements-dev.txt`)**: pytest, pytest-asyncio, pytest-cov, ruff, mypy, pip-audit, pre-commit, factory-boy, respx.

**Frontend**: react, react-router-dom, axios, recharts, tailwindcss (follow Tailwind's current Vite setup guide), plus vitest and testing-library for tests, eslint and prettier.

Pin exact versions with a lock file (`pip-compile` or `uv`, and `package-lock.json`).

## 4. Daily commands

| Task | Command |
|---|---|
| Lint and format backend | `ruff check . && ruff format .` |
| Type-check | `mypy app` |
| Backend tests | `pytest -q --cov=app` |
| New migration | `alembic revision --autogenerate -m "describe change"` then review the file by hand |
| Apply / undo migration | `alembic upgrade head` / `alembic downgrade -1` |
| Frontend lint and tests | `npm run lint && npm test` |
| Production frontend build | `npm run build` |
| Audit dependencies | `pip-audit` and `npm audit` |
| Run ML training | `python -m app.modules.ml.train --task views --env local` |
| Generate heatmap demo | `python creatorlens_heatmaps.py` |

## 5. CI build (GitHub Actions)

On every pull request: install, `ruff`, `mypy`, `pytest` against a PostgreSQL service container, migration up-and-down test, frontend lint, test and build, `pip-audit`, `npm audit`, secret scan. On merge to `main`: build and tag Docker images and deploy to staging (see `deployment.md`).

## 6. Testing the main flows by hand

1. Register, verify the email (use a local mail catcher such as Mailpit), log in.
2. Connect YouTube with a Google test user (needed while the OAuth app is unverified).
3. Trigger a sync and check snapshots in the database.
4. Open the dashboard, findings, heatmaps, assistant, recommendations.
5. Accept a recommendation, then simulate a later sync and confirm the outcome job runs.
6. Disconnect and delete the account; confirm data is removed.

## 7. Common errors

| Symptom | Likely cause and fix |
|---|---|
| `redirect_uri_mismatch` from Google | The redirect URI in Google Cloud must exactly match `GOOGLE_REDIRECT_URI`, including scheme, port and path |
| Access blocked: app not verified | Add your account as a test user while verification is pending |
| `extension "vector" does not exist` | Use a pgvector-enabled PostgreSQL image; run `CREATE EXTENSION vector` in the first migration |
| CORS error in browser | Add the frontend origin to `CORS_ORIGINS`; cookies need matching `SameSite` and domain settings |
| Cookies not sent locally | Use the same site for frontend and API during development, or configure the dev proxy |
| Celery tasks never run | Worker not started, wrong `REDIS_URL`, or task module not imported in `worker.py` |
| Alembic detects no changes | Models not imported in `alembic/env.py` |
| Matplotlib memory growth | Use the `Figure` class, not `pyplot`, in server code |
| YouTube 403 quota exceeded | Reduce sync frequency; check the quota manager and cache |
| Analytics API returns no retention | Metric not available for that video or channel; show the "unavailable" message instead of an error |
| Instagram insights empty | Account must be a professional account with the needed permissions approved |

## 8. Build output

- Backend image: `backend/Dockerfile`, runs `uvicorn` with multiple workers behind the platform's proxy.
- Worker image: same image, different command.
- Frontend: static files from `npm run build`, served by the platform's static hosting or an Nginx container.

