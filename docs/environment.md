# CreatorLens AI: Environment and Secrets

## 1. Environments

| Environment | Purpose | Data | URL (example) |
|---|---|---|---|
| local | Development | Demo data and your own test accounts | localhost |
| staging | Pre-release testing, mirrors production | Test accounts only, never real user data | staging.yourdomain.com |
| production | Real users | Real data | app.yourdomain.com |

Each environment has its own database, Redis, OAuth client, encryption keys and secrets. **Never reuse a production secret anywhere else.**

## 2. Variables

Load through `pydantic-settings`. The app must refuse to start in staging or production if a required variable is missing or has a development default.

### Core

| Variable | Required | Description |
|---|---|---|
| `APP_ENV` | yes | `local`, `staging` or `production` |
| `APP_BASE_URL` | yes | Public API URL |
| `FRONTEND_URL` | yes | Public frontend URL, used in emails and redirects |
| `CORS_ORIGINS` | yes | Comma-separated allow-list; never `*` in production |
| `COOKIE_DOMAIN` | prod | Domain for auth cookies |
| `SECRET_KEY` | yes | Signing key for tokens (long random value) |
| `LOG_LEVEL` | no | Default `INFO` |
| `DEMO_MODE_ENABLED` | no | Enables public demo mode with synthetic data |

### Data

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `OBJECT_STORAGE_*` | Bucket, endpoint, access key and secret for reports and uploads |

### Security

| Variable | Description |
|---|---|
| `TOKEN_ENCRYPTION_KEYS` | Comma-separated list of keys, newest first, with ids (supports rotation) |
| `ARGON2_*` | Optional cost tuning parameters |
| `RATE_LIMIT_DEFAULT`, `RATE_LIMIT_AUTH` | For example `100/minute`, `5/minute` |
| `SESSION_ACCESS_TTL_MIN`, `SESSION_REFRESH_TTL_DAYS` | Token lifetimes |

### Integrations

| Variable | Description |
|---|---|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google OAuth client |
| `GOOGLE_REDIRECT_URI` | Must match the console exactly |
| `YOUTUBE_SCOPES` | Minimum scopes only |
| `META_APP_ID`, `META_APP_SECRET`, `META_REDIRECT_URI` | Meta developer app |
| `FEATURE_INSTAGRAM` | `true` only after approval |
| `FEATURE_BENCHMARKING` | Feature flag |

### AI

| Variable | Description |
|---|---|
| `LLM_API_KEY` | Provider key |
| `LLM_MODEL_DEFAULT` | Model for assistant and recommendations (check the provider's current model list) |
| `LLM_MODEL_FAST` | Cheaper model for summaries |
| `LLM_MAX_TOKENS`, `LLM_TIMEOUT_S` | Limits |
| `AI_MONTHLY_QUOTA_FREE`, `AI_MONTHLY_QUOTA_PAID` | Per-user quotas |
| `EMBEDDING_MODEL` | Local multilingual model name, for example `intfloat/multilingual-e5-small` |
| `MODEL_REGISTRY_PATH` | Where trained models and cards are stored |

### Email and monitoring

| Variable | Description |
|---|---|
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | Email delivery (use a mail catcher locally) |
| `SENTRY_DSN` | Error monitoring |
| `ENABLE_METRICS` | Expose metrics endpoint to internal network only |

## 3. `.env.example` (commit this, never `.env`)

```dotenv
APP_ENV=local
APP_BASE_URL=http://localhost:8000
FRONTEND_URL=http://localhost:5173
CORS_ORIGINS=http://localhost:5173
SECRET_KEY=change-me
DATABASE_URL=postgresql+psycopg://creatorlens:creatorlens@localhost:5432/creatorlens
REDIS_URL=redis://localhost:6379/0
TOKEN_ENCRYPTION_KEYS=k1:generate-with-command-below
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/integrations/youtube/callback
META_APP_ID=
META_APP_SECRET=
FEATURE_INSTAGRAM=false
LLM_API_KEY=
LLM_MODEL_DEFAULT=
LLM_MODEL_FAST=
EMBEDDING_MODEL=intfloat/multilingual-e5-small
SMTP_HOST=localhost
SMTP_PORT=1025
EMAIL_FROM=no-reply@localhost
DEMO_MODE_ENABLED=true
```

## 4. Generating secrets

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"               # SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # encryption key
```

## 5. OAuth setup per environment

| Item | Rule |
|---|---|
| Redirect URIs | One exact URI per environment, registered in Google Cloud and Meta |
| Scopes | Minimum required; each addition is recorded in `memory.md` |
| Test users | Add testers while the app is unverified |
| Consent screen | Links to the live privacy policy and terms |
| Secrets | Different client secret per environment |

## 6. Secret handling

- Local: `.env` file, ignored by Git.
- CI: GitHub Actions encrypted secrets; staging and production use separate secret sets with required reviewers for production.
- Production: hosting platform's secret manager. Never in images, never in the repository, never in the frontend bundle.
- Only variables prefixed `VITE_` reach the frontend, and they must contain no secrets (API base URL only).
- Rotation: rotate on any suspected exposure, when someone leaves the project, and at least yearly. Rotate encryption keys by adding a new key at the front of `TOKEN_ENCRYPTION_KEYS`, re-encrypting in a job, then retiring the old key.
- If a secret is ever committed: treat it as leaked, rotate immediately, then clean history.

