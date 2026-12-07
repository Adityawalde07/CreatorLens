# CreatorLens AI: Deployment

## 1. Target setup

Recommended for v1.0: a managed platform such as Render or Railway, because it provides managed PostgreSQL, Redis, HTTPS and deploy-on-push with little operations work. A single VPS running Docker Compose is a cheaper alternative if you accept doing patching, backups and monitoring yourself. AWS, Google Cloud or Azure are fine later when scale or compliance needs grow. Check current pricing and free-tier limits on the provider's site before choosing; they change often.

| Service | Runs | Notes |
|---|---|---|
| `api` | FastAPI with uvicorn workers | Health check `/health`, readiness `/ready` |
| `worker` | Celery worker | Same image as API, different command |
| `beat` | Celery beat scheduler | Exactly one instance |
| `frontend` | Static build | CDN-backed static hosting |
| `db` | PostgreSQL 16 with pgvector | Managed, automated backups, private network |
| `redis` | Redis 7 | Private network, persistence optional |
| `storage` | Object storage | Reports and uploads, private, signed URLs |

Pick a region close to most users (for an India audience, an Indian or nearby Asian region) and keep database, API and worker in the same region.

## 2. Docker

**`backend/Dockerfile` (outline)**

```dockerfile
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

Notes: run as a non-root user; no secrets in the image; pin the base image; scan the image in CI. The machine-learning libraries make the image large, so consider a separate worker image if size matters.

**`docker-compose.yml` (local and simple VPS)**

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    environment: { POSTGRES_USER: creatorlens, POSTGRES_PASSWORD: creatorlens, POSTGRES_DB: creatorlens }
    volumes: [pgdata:/var/lib/postgresql/data]
    ports: ["5432:5432"]
  redis:
    image: redis:7
    ports: ["6379:6379"]
  api:
    build: ./backend
    env_file: .env
    depends_on: [db, redis]
    ports: ["8000:8000"]
  worker:
    build: ./backend
    command: celery -A app.worker worker -l info
    env_file: .env
    depends_on: [db, redis]
  beat:
    build: ./backend
    command: celery -A app.worker beat -l info
    env_file: .env
    depends_on: [db, redis]
  frontend:
    build: ./frontend
    ports: ["5173:80"]
volumes:
  pgdata:
```

On a production VPS, do not publish the database or Redis ports to the internet, and put Caddy or Nginx in front for HTTPS.

## 3. CI/CD with GitHub Actions

```yaml
name: ci
on: [pull_request, push]
jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env: { POSTGRES_PASSWORD: test, POSTGRES_DB: test }
        ports: ["5432:5432"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -r backend/requirements.txt -r backend/requirements-dev.txt
      - run: cd backend && ruff check . && mypy app && pytest -q
      - run: cd backend && pip-audit
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: lts/* }
      - run: cd frontend && npm ci && npm run lint && npm test && npm run build && npm audit --omit=dev
```

Pipeline stages:

1. **Pull request:** the checks above plus migration up/down test and secret scan.
2. **Merge to `main`:** build images, tag with the commit SHA, deploy to staging automatically.
3. **Staging checks:** smoke tests (login, sync with a test account, dashboard, assistant).
4. **Production:** manual approval, then deploy the same image tag that passed staging. Never rebuild for production.

## 4. Release procedure

1. Confirm `release-checklist.md` is complete.
2. Take a fresh database backup and note its identifier.
3. Deploy the API and worker with the new image. Run migrations as a separate pre-deploy step (`alembic upgrade head`), using expand/contract changes so the old version still works during the rollout.
4. Deploy the frontend.
5. Run smoke tests against production.
6. Watch errors, latency, job queue length, and API quota for at least 30 minutes, then check again after 24 and 48 hours.

## 5. Domain, HTTPS and email

- Point the domain's DNS to the platform. Use `app.` for the product and `api.` for the API, or a single domain with `/api`.
- HTTPS certificates are automatic on managed platforms. Enable HSTS and redirect HTTP to HTTPS.
- Set SPF, DKIM and DMARC for the sending domain so verification and reset emails are delivered.
- Update OAuth redirect URIs and consent-screen links for the production domain.

## 6. Monitoring and logging

| Need | Approach |
|---|---|
| Errors | Sentry for API, worker and frontend, with personal data scrubbing |
| Logs | Structured JSON logs to the platform's log service; no tokens or passwords |
| Uptime | External uptime check on `/health` with alerts |
| Jobs | Alert when queue length grows, a task fails repeatedly, or sync has not succeeded for an account in 24 hours |
| Quota | Alert at 80% of YouTube daily quota |
| AI spend | Daily total and per-user usage with an alert on spikes |
| Database | Connection count, slow queries, disk usage |

## 7. Backups

- Automated daily PostgreSQL backups with point-in-time recovery if the platform offers it; keep at least 14 days.
- Test a restore into a scratch database before launch and then monthly. A backup that has never been restored is not a backup.
- Back up object storage or enable versioning.
- Model files and model cards are version-controlled or stored in object storage.

## 8. Scaling notes

Scale the API horizontally first (stateless), then the workers. Add a PostgreSQL read replica or connection pooler when needed. Cache dashboard aggregates in Redis. Move heavy ML training off the main worker if it affects sync latency.

## 9. Security at deploy time

Private network between services, database not publicly reachable, least-privilege database users (the app user cannot bypass Row-Level Security), platform firewall rules, secrets in the platform secret manager, image scanning, automatic security updates for the base image, and restricted access to the production dashboard with two-factor authentication.

