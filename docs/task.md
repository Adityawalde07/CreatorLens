# CreatorLens AI: Tasks

You asked for one overall build, not separate releases, so this file covers the whole v1.0 scope as a single plan. Tasks are grouped by workstream and ordered by **dependency**: later tasks need earlier ones. Status key: `[ ]` todo, `[~]` in progress, `[x]` done. Reference task IDs in commits and pull requests.

## 0. Dependency order (read first)

1. Foundation (WS-A) comes before everything.
2. Auth and security base (WS-B) and database (WS-C) come before any user-facing data.
3. YouTube connection and sync (WS-D) comes before analytics, diagnosis, ML and the assistant, because they all need real data. Use demo data (WS-C) in the meantime.
4. Analytics and diagnosis (WS-E) come before ML (WS-F) and GenAI (WS-G).
5. The tracking loop (WS-H) needs findings and recommendations.
6. Frontend (WS-J) is built alongside each backend piece against the API in `architecture.md`.
7. Hardening, deployment and release (WS-K, WS-L) run through the end, with a final pass before launch.

External approvals (Google verification, Meta review) have long waiting times: start them in week 1 (task A-9).

## WS-A: Foundation

- [x] A-1 Create the repository, folder layout, `.gitignore`, `.env.example`
- [x] A-2 Backend skeleton: FastAPI app factory, config, logging, health and ready endpoints
- [x] A-3 Frontend skeleton: Vite + React, Tailwind, React Router, Axios client, design tokens from `design.md`
- [x] A-4 Docker Compose with API, worker, beat, PostgreSQL (pgvector), Redis
- [x] A-5 CI workflow: ruff, mypy, pytest, frontend lint and tests, pip-audit, npm audit, secret scan
- [x] A-6 Pre-commit hooks and editorconfig
- [x] A-7 Decide brand name; register domain
- [ ] A-8 Create Google Cloud project; configure OAuth consent screen
- [ ] A-9 Submit Google OAuth verification (start early); create Meta developer app and begin app review
- [x] A-10 Draft privacy policy and terms of service

## WS-B: Authentication and security base

- [x] B-1 User model, registration, Argon2id hashing, password rules
- [x] B-2 Email service and email verification
- [x] B-3 Login, logout, refresh rotation, httpOnly cookies, CSRF protection
- [x] B-4 Forgot and reset password
- [x] B-5 Session list and revoke
- [x] B-6 TOTP two-factor with recovery codes
- [x] B-7 Rate limiting (per IP and per user), lockout backoff
- [x] B-8 Security headers, strict CORS, CSP
- [x] B-9 Audit log service
- [ ] B-10 Google sign-in (optional)
- [x] B-11 Tests: auth failures, brute force, tenant isolation

## WS-C: Database and data

- [x] C-1 SQLAlchemy models and Alembic migrations for all tables in `architecture.md`
- [x] C-2 Row-Level Security policies and a test proving user A cannot read user B
- [x] C-3 Token vault: encryption, key id, rotation
- [x] C-4 Indexes and constraints review
- [x] C-5 Demo data generator (clearly flagged, separate from real data)
- [ ] C-6 CSV import with schema validation for YouTube and Instagram exports
- [ ] C-7 Retention purge and deletion jobs; data export endpoint

## WS-D: Platform integrations

- [ ] D-1 Generic OAuth flow with state and PKCE
- [ ] D-2 YouTube OAuth, scopes, callback, reconnect and revoke handling
- [ ] D-3 YouTube Data API client: channel, videos, metadata, thumbnails
- [ ] D-4 YouTube Analytics API client: views, watch time, average view duration, retention curve, traffic sources, impressions and CTR where available
- [ ] D-5 Quota manager and Redis token bucket
- [ ] D-6 Initial sync (resumable) and incremental sync jobs
- [ ] D-7 Daily snapshot job (append-only)
- [ ] D-8 Metric availability map and "why unavailable" messages
- [ ] D-9 Instagram OAuth and professional-account checks (behind feature flag until approved)
- [ ] D-10 Instagram insights client and normalisation to the shared schema with platform-specific definitions kept separate
- [ ] D-11 Disconnect: revoke token, stop sync, keep or delete data by user choice
- [ ] D-12 Tests with recorded API fixtures and failure cases (expired token, revoked, quota)

## WS-E: Analytics and diagnosis

- [ ] E-1 Metric service: daily, weekly, monthly, period comparison
- [ ] E-2 Best and worst content, trend detection
- [ ] E-3 Health score with transparent components
- [ ] E-4 Rules and statistics for findings: irregular uploads, low CTR, low retention, low engagement, declining views
- [ ] E-5 Evidence builder and confidence scoring
- [ ] E-6 Retention curve analysis: find drop-off point
- [ ] E-7 Shorts versus long-form separation
- [ ] E-8 Findings persistence, refresh job, finding status
- [ ] E-9 Matplotlib heatmap service integrated with API (`/charts/*`) with per-user caching
- [ ] E-10 Tests with known fixtures

## WS-F: Machine learning

- [ ] F-1 Feature engineering without leakage (time-aware)
- [ ] F-2 Baselines (rolling median) and chronological split harness
- [ ] F-3 View range model with quantile outputs
- [ ] F-4 Engagement prediction
- [ ] F-5 Subscriber growth forecast
- [ ] F-6 Performance classifier (above or below own median)
- [ ] F-7 Anomaly detection
- [ ] F-8 Embedding service and topic clustering
- [ ] F-9 Idea validator: nearest past videos plus range
- [ ] F-10 Model registry, versioning, evaluation gate, model cards
- [ ] F-11 Data gates and `insufficient_data` responses
- [ ] F-12 Prediction monitoring: store actual versus predicted, drift report
- [ ] F-13 SHAP explanations for outlier videos
- [ ] F-14 Pooled model with consent (only if consented data exists)

## WS-G: Generative AI and assistant

- [ ] G-1 Provider-agnostic LLM client, retries, timeouts, quota enforcement
- [ ] G-2 Prompt library and structured outputs
- [ ] G-3 Title, description, tag and idea generators grounded in creator history
- [ ] G-4 Thumbnail suggestion generator from vision measurements
- [ ] G-5 Posting-time suggestion from heatmap data with caveats
- [ ] G-6 Assistant tools: metrics, compare periods, top content, retention, findings, predictions, comment search
- [ ] G-7 Assistant orchestration with streaming
- [ ] G-8 Grounding check and safe fallback
- [ ] G-9 Multilingual replies: English, Hindi, Marathi, Hinglish
- [ ] G-10 Comment analysis: themes, questions, sentiment; prompt-injection defence
- [ ] G-11 Evaluation set of 50 to 100 questions; run in CI
- [ ] G-12 Weekly brief generation

## WS-H: Growth system

- [ ] H-1 Recommendation lifecycle: new, accepted, done, measuring, result
- [ ] H-2 Baseline capture when a recommendation is accepted
- [ ] H-3 Outcome measurement job with control comparison and caveat
- [ ] H-4 Goals CRUD and progress
- [ ] H-5 Learning plan generator from findings (30 days), tasks, reminders
- [ ] H-6 Experiment lab: create, track, close, analysis with uncertainty
- [ ] H-7 Benchmarking: peer groups, public-data collection, method text
- [ ] H-8 Content calendar CRUD
- [ ] H-9 Report generation: weekly and monthly, PDF export
- [ ] H-10 Thumbnail analysis service: dimensions, brightness, contrast, clutter, text readability, faces, colour
- [ ] H-11 Secure upload handling for thumbnails and CSV

## WS-J: Frontend

- [x] J-1 Layout, navigation, auth guards, API hooks, error boundary
- [x] J-2 Login and signup, password recovery, email verification screens
- [ ] J-3 Landing page
- [ ] J-4 Onboarding with skip
- [ ] J-5 Connections: connect, reconnect, disconnect, upload CSV
- [ ] J-6 Dashboard
- [ ] J-7 AI Analytics: finding cards, health breakdown, heatmaps
- [ ] J-8 AI Assistant chat with evidence chips
- [ ] J-9 Recommendations page
- [ ] J-10 Growth Tracking: recommendation tracker, goals, experiments
- [ ] J-11 Learning path and calendar
- [ ] J-12 Benchmarks and reports
- [ ] J-13 Settings and security: 2FA, sessions, consents, export, delete
- [ ] J-14 Metric tooltips, all UI states, demo mode badge
- [ ] J-15 Accessibility pass and responsive pass (360 px up)
- [ ] J-16 Frontend tests for critical flows

## WS-K: Hardening

- [ ] K-1 Penetration-style test list: authz, IDOR, injection, upload abuse, CSRF, rate limits
- [ ] K-2 Privacy tests: export, deletion, disconnect, consent
- [ ] K-3 Load test the dashboard and sync paths
- [ ] K-4 Backup and restore drill
- [ ] K-5 Error monitoring, structured logs, alerting
- [ ] K-6 Dependency and container image scan clean
- [ ] K-7 Full regression run

## WS-L: Deployment and launch

- [ ] L-1 Production Dockerfiles
- [ ] L-2 Staging environment and CD pipeline
- [ ] L-3 Production environment, domain, HTTPS
- [ ] L-4 Secrets configured per `environment.md`
- [ ] L-5 Run `release-checklist.md`
- [ ] L-6 Launch with a small group of real creators; collect before and after results
- [ ] L-7 Post-launch watch (first 48 hours) and fixes

## Cut line (if time runs out)

Everything above is the target. If a deadline forces cuts, drop in this order, last item first, and keep a note in `memory.md`: pooled model (F-14), benchmarking (H-7), Instagram (D-9, D-10), SHAP explanations (F-13), Google sign-in (B-10), idea validator (F-9). Never cut tenant isolation, token encryption, grounding checks, honest UI states, or the recommendation tracking loop.

