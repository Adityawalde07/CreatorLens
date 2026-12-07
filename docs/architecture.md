# CreatorLens AI: Architecture

## 1. Style

A **modular monolith**: one FastAPI codebase with clear internal modules, plus a separate worker process for background jobs. No microservices in v1.0. Each module owns its tables and exposes a small service interface, so any of them can be extracted later.

## 2. System overview

```mermaid
flowchart LR
  U[Browser: React SPA] -->|HTTPS, cookies| API[FastAPI API]
  API --> PG[(PostgreSQL + pgvector)]
  API --> R[(Redis)]
  W[Celery worker + beat] --> PG
  W --> R
  API -->|enqueue| R
  W --> YT[YouTube Data + Analytics APIs]
  W --> IG[Instagram / Meta APIs]
  API --> LLM[LLM API]
  W --> LLM
  API --> OBJ[(Object storage: reports, uploads)]
```

## 3. Repository layout

```
creatorlens/
  backend/
    app/
      main.py                 # app factory, middleware, routers
      core/                   # config, security, logging, db, deps
      modules/
        auth/                 # users, sessions, 2FA, email
        integrations/         # youtube/, instagram/, oauth, token vault
        ingestion/            # sync jobs, CSV import, normalisation
        analytics/            # metrics, periods, comparisons
        diagnosis/            # rules + stats, findings
        ml/                   # features, training, inference, registry
        genai/                # llm client, prompts, tools, evals
        assistant/            # conversations, tool-calling loop
        vision/               # thumbnail analysis
        learning/             # goals, plans, tasks, reminders
        experiments/          # lab, control-group analysis
        benchmarking/         # peer groups, public data
        tracking/             # recommendation lifecycle + outcomes
        reports/              # PDF + charts (matplotlib)
        privacy/              # consent, export, deletion
      worker.py               # Celery app + schedules
    alembic/                  # migrations
    tests/
  frontend/                   # React + Tailwind + Recharts
  ml/                         # notebooks, training scripts, model cards
  docs/                       # these .md files
  docker-compose.yml
  .github/workflows/
```

## 4. Backend module rules

- Routers handle HTTP only. Services hold logic. Repositories hold queries.
- Every query that touches user data takes `user_id` and is covered by PostgreSQL Row-Level Security as a second layer.
- Modules call each other through service functions, never through each other's tables.
- Pydantic schemas validate every input and shape every output.

## 5. Data model

Time-series tables are append-only snapshots. All user-owned tables carry `user_id` and an RLS policy.

| Table | Purpose and key columns |
|---|---|
| users | id, email, password_hash (Argon2id), email_verified_at, totp_secret_enc, status, created_at |
| user_profiles | user_id, display_name, niche, audience_size_band, goals, language, timezone |
| sessions | id, user_id, refresh_hash, user_agent, ip_hash, expires_at, revoked_at |
| consents | user_id, type (e.g. model_training), granted, version, at |
| connected_accounts | id, user_id, platform, external_id, scopes, status (active, expired, revoked) |
| oauth_tokens | account_id, access_enc, refresh_enc, key_id, expires_at |
| channels | id, account_id, platform, handle, created_at |
| content_items | id, channel_id, platform, external_id, kind (video, short, reel, post), title, description, published_at, duration_s, tags, thumbnail_ref |
| channel_snapshots | channel_id, captured_at, followers, total_views, metrics jsonb |
| content_snapshots | content_id, captured_at, views, likes, comments, shares, saves, impressions, ctr, avg_view_duration, metrics jsonb |
| retention_curves | content_id, captured_at, bins real[100] |
| thumbnail_features | content_id, features jsonb, analysed_at |
| content_embeddings | content_id, embedding vector, model |
| findings | id, user_id, channel_id, code, problem, evidence jsonb, possible_cause, confidence, action, monitor_metric, created_at, status |
| recommendations | id, user_id, finding_id, kind, text, status, baseline jsonb, accepted_at, done_at |
| recommendation_outcomes | recommendation_id, window, after jsonb, delta jsonb, method, caveat |
| predictions | id, content_id or draft_ref, model_version_id, low, mid, high, created_at, actual |
| model_versions | id, name, version, metrics jsonb, data_window, card_path, active |
| goals | id, user_id, metric, target, deadline, status |
| learning_plans / learning_tasks | plan_id, week, task, status, due_at, linked_finding_id |
| experiments / experiment_observations | hypothesis, change, start_at, control_set, before, after, result jsonb, caveat |
| conversations / messages | user_id, role, content, tool_calls jsonb, grounded_ok |
| ai_usage | user_id, month, tokens_in, tokens_out, cost_est |
| reports | user_id, period, file_ref, created_at |
| audit_logs | user_id, action, target, ip_hash, at |
| benchmark_groups | id, niche, size_band, method |

Indexes: `(channel_id, published_at)`, `(content_id, captured_at)`, `(user_id, created_at)` on user-owned tables, HNSW or IVFFlat on embeddings. Migrations use Alembic with the **expand/contract** pattern (see `rollback.md`).

## 6. Ingestion and jobs

| Job | Schedule | Notes |
|---|---|---|
| initial_sync | On connect | Backfills history in chunks, resumable |
| incremental_sync | Every 6 hours per active account | Only changed items, quota-aware |
| daily_snapshot | Daily | Writes snapshots, never overwrites |
| run_diagnosis | After each sync | Produces findings from facts |
| measure_outcomes | Daily | Checks measuring recommendations whose window has ended |
| train_models | Weekly | Registry write, evaluation gate before activation |
| weekly_brief / reminders | Weekly / daily | Email, in-app |
| retention_purge | Daily | Applies retention policy and deletion requests |

Jobs are idempotent, retry with backoff, and respect per-platform rate limits through a Redis token bucket. Token refresh failure marks the account `expired` and prompts the user to reconnect.

## 7. Analytics, diagnosis and ML

**Facts layer.** `analytics` computes metrics and period comparisons deterministically. `diagnosis` turns facts into findings using rules and statistics (rolling medians, percentile vs own baseline, change-point detection). Output is a structured object, not prose.

**ML (`ml/`).**

| Task | Method | Gate |
|---|---|---|
| View range | Quantile gradient boosting (e.g. 10th/50th/90th percentile), baseline = rolling median | Minimum video count; chronological split; beats baseline |
| Engagement prediction | Gradient boosting / XGBoost | Same |
| Subscriber forecast | Statsmodels time series | Minimum history length |
| Performance class | Logistic regression or tree model on above/below own median | Same |
| Anomaly | Isolation Forest plus robust z-score | Minimum history |
| Content clustering | Embeddings + K-Means | Minimum video count |

Rules: chronological splits only, no leakage (features computed only from data before publish time), metrics MAE, RMSE, R², and for classification precision, recall, F1. Every model gets a model card (data window, features, target, limits, metrics). Predictions below the gate return `insufficient_data`. Models trained on synthetic data are marked `demo` and never shown as validated.

**Improvement tracking and experiments.** Outcomes compare a treated set against a control set (untouched content or channel trend) using difference-in-differences or a Bayesian time-series approach, and always attach a caveat. Results are reported as "observed change", with an interval, never as proven cause.

## 8. GenAI architecture

```mermaid
flowchart TD
  Q[User question] --> A[Assistant orchestrator]
  A -->|tool calls| T[Tools: get_metrics, compare_periods, top_content, get_retention, get_findings, get_predictions, search_comments]
  T --> F[Facts layer + DB]
  A --> LLM[LLM]
  LLM --> V[Grounding check]
  V -->|numbers verified| R[Reply]
  V -->|mismatch| X[Regenerate or refuse]
```

- **Tool calling over structured metrics**, not vector RAG. Embeddings (pgvector) are used only for text: titles, descriptions, comments.
- **Provider-agnostic client** in `genai/` with model names from environment variables.
- **Structured output** (JSON schemas) for titles, ideas, findings explanations.
- **Grounding check:** every number in a reply must match a tool result; otherwise the reply is regenerated or replaced with a safe answer.
- **Prompts** live in versioned files, with an evaluation set of 50-100 questions run in CI.
- **Safety:** prompt-injection defence for comment text (treated as data), output filtering for claims like "guaranteed" or "viral".
- **Multilingual:** replies in the user's language; numbers and metric names stay consistent.
- **Cost:** per-user monthly quota in `ai_usage`, response caching, cheaper model for routine summaries.
- **Embeddings:** a local multilingual model (configured in `environment.md`) so Hindi and Marathi text works without another paid API.

## 9. Security architecture

| Layer | Controls |
|---|---|
| Passwords | Argon2id, breached-password check, rate-limited login, lockout backoff |
| Sessions | Short-lived access token plus rotating refresh token in httpOnly, Secure, SameSite cookies; CSRF protection on state-changing requests; session list and revoke |
| 2FA | TOTP, optional, recovery codes hashed |
| OAuth | State, PKCE, minimum scopes, exact redirect URIs, revoke on disconnect |
| Token vault | OAuth tokens encrypted with AES-GCM or Fernet; keys from environment/secret manager; key rotation supported (key_id column) |
| Authorisation | Dependency-injected `current_user`; every service takes `user_id`; RLS in PostgreSQL |
| Input | Pydantic validation, parameterised SQL through SQLAlchemy, upload type/size/content checks, image re-encoding |
| Transport | TLS everywhere, HSTS, strict CORS allow-list, security headers and CSP |
| Abuse | Rate limiting (per IP and per user), AI quotas, request size limits |
| Supply chain | Dependency pinning, `pip-audit` and `npm audit` in CI, secret scanning, Dependabot |
| Logging | Structured logs, no tokens, passwords or full emails; audit log for sensitive actions |
| Privacy | Consent records, export, deletion, retention purge, no shared training without explicit consent |

## 10. Charts and reports

- Interactive charts: Recharts in React.
- Static images and PDF reports: matplotlib (object-oriented `Figure` API, no `pyplot` state) in `reports/`. Includes posting-time, correlation, upload-calendar and retention heatmaps. Cells with too little data are greyed out, never faked.
- PDF assembly: ReportLab or WeasyPrint, stored in object storage with signed, expiring URLs.

## 11. API surface (REST, `/api/v1`)

| Area | Endpoints |
|---|---|
| Auth | POST /auth/register, /auth/verify-email, /auth/login, /auth/logout, /auth/refresh, /auth/forgot-password, /auth/reset-password, /auth/2fa/enable, /auth/2fa/verify; GET /auth/sessions; DELETE /auth/sessions/{id} |
| Me | GET/PATCH /me, GET /me/export, DELETE /me, GET/PUT /me/consents |
| Integrations | GET /integrations; GET /integrations/{platform}/connect; GET /integrations/{platform}/callback; POST /integrations/{id}/sync; DELETE /integrations/{id}; POST /uploads/csv |
| Analytics | GET /analytics/overview, /analytics/timeseries, /analytics/compare, /analytics/content, /analytics/content/{id}, /analytics/retention/{id} |
| Findings | GET /findings, GET /findings/{id}, POST /findings/refresh |
| Predictions | POST /predictions/idea, GET /predictions/content/{id} |
| Recommendations | GET /recommendations, PATCH /recommendations/{id} (status), GET /recommendations/{id}/outcome, POST /recommendations/titles, /descriptions, /tags, /ideas, /thumbnail-tips |
| Assistant | GET/POST /conversations, POST /conversations/{id}/messages (streamed) |
| Thumbnails | POST /thumbnails/analyse |
| Learning | GET/POST /goals, GET /learning/plan, PATCH /learning/tasks/{id}, POST /learning/plan/regenerate |
| Experiments | GET/POST /experiments, GET /experiments/{id}, POST /experiments/{id}/close |
| Benchmarks | GET /benchmarks/{channel_id} |
| Calendar and reports | GET/POST/PATCH/DELETE /calendar/items; GET /reports; POST /reports/generate; GET /reports/{id}/download |
| Charts | GET /charts/posting-time, /charts/correlation, /charts/upload-calendar, /charts/retention |
| System | GET /health, GET /ready |

All endpoints require authentication except auth, health and demo mode. Errors use one consistent problem-details shape.

## 12. Key decisions

| ID | Decision | Reason |
|---|---|---|
| D1 | Modular monolith | One developer, simpler operations |
| D2 | PostgreSQL + pgvector | One datastore for relational and vector data |
| D3 | Celery + Redis | Widely documented, has scheduling |
| D4 | Tool-calling assistant, not vector RAG, for metrics | Metrics are structured and must be exact |
| D5 | Statistical baselines before ML | Tiny per-creator datasets |
| D6 | Matplotlib for reports and heatmaps, Recharts for interactive charts | Right tool per output |
| D7 | Feature flags for Instagram and benchmarking | External approvals can delay them |
| D8 | Expand/contract migrations | Safe rollbacks |

