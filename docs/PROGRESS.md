# CreatorLens AI — Build Progress

## Product Understanding (Summary)
1. CreatorLens AI is a modular-monolith web SaaS for beginner and growing creators on YouTube and Instagram.
2. It follows one core loop: Detect → Explain → Recommend → Learn → Experiment → Measure.
3. Official OAuth only (no scraping, no social passwords); encrypted refresh tokens with key rotation.
4. Historical analytics are stored as append-only snapshots with strict `user_id` filtering + PostgreSQL RLS.
5. Deterministic analytics and rule-based findings produce structured evidence and confidence levels.
6. ML models use chronological splits, leakage guards, data gates (`insufficient_data`), baselines, and model cards.
7. A provider-agnostic GenAI assistant answers metric questions strictly via read-only tools and a grounding check.
8. Growth features include recommendation outcome tracking (with causal caveats), 30-day learning paths, experiment lab, content calendar, thumbnail analysis, heatmaps, and PDF reports.
9. Mock-first architecture (`INTEGRATIONS_MODE=mock`, `LLM_PROVIDER=fake`, `EMBEDDING_PROVIDER=stub`) lets the full app run offline without external credentials, with demo data clearly labelled.
10. Honesty rules forbid virality promises, guaranteed growth claims, or ungrounded numbers from the LLM.

## Milestones

| Milestone | Tasks | Status | Gate |
|---|---|---|---|
| **M0 Foundation** | A-1 to A-7, A-10 | `done` | Compose, `/health` & `/ready`, lint/types/tests, frontend build, CI valid |
| **M1 Auth, database, security base** | B-1 to B-9, B-11, C-1 to C-5, J-1, J-2 | `done` | Auth flows, RLS, tenant isolation tests, token vault, up/down migrations |
| **M2 Integrations** | D-1 to D-12, C-6, J-4, J-5 | `in_progress` | Mock connect/sync/snapshots/CSV UI e2e; live clients unit-tested; error states |
| **M3 Analytics and diagnosis** | E-1 to E-10, J-6, J-7 | `pending` | Findings with evidence/confidence, heatmaps, Dashboard & AI Analytics API data |
| **M4 Machine learning** | F-1 to F-13, F-14 guard | `pending` | Chronological splits, leakage tests, beats baseline, data gates, model cards |
| **M5 GenAI and assistant** | G-1 to G-12, J-8, J-9 | `pending` | Grounding check, CI eval set, prompt-injection & cross-user tests, quota, multilingual |
| **M6 Growth system** | H-1 to H-11, C-7, B-10, J-10 to J-12 | `pending` | Recommendation outcomes, learning path, experiments, calendar, benchmarks, PDF, export/delete |
| **M7 Hardening and release prep** | J-3, J-13 to J-16, K-1 to K-7, L-1 to L-4 | `pending` | Regression, S-01..S-21, load scripts, backup/restore, a11y, Playwright, `make verify` |

## Decisions
- Product branding locked to `CreatorLens AI` (`PRODUCT_NAME` constant); mockup's "CreatorWise" ignored.
- Mock-first defaults (`INTEGRATIONS_MODE=mock`, `LLM_PROVIDER=fake`, `EMBEDDING_PROVIDER=stub`).
- Feature flags `FEATURE_INSTAGRAM=false`, `FEATURE_BENCHMARKING=false`, `FEATURE_GOOGLE_SIGNIN=false` by default.
- Host environment lacks Docker/PostgreSQL/Redis locally; backend supports PostgreSQL 16 + pgvector in Docker/CI and SQLite async/sync test harness locally (live Docker/RLS verification logged in `docs/KNOWN_GAPS.md`).

## Blockers
- Docker Desktop / PostgreSQL / Redis are not installed on this Windows host, so `docker compose up` and live Postgres RLS execution cannot be run locally without Docker. All Docker/Compose/Postgres/RLS code and tests will be written completely and verified via syntax/config checks and local test suites.

## Current Task Plan
M1 Auth, database, and security base complete and verified (19 backend tests, 2 frontend tests, Alembic up/down/check clean). Starting M2 (Platform integrations):
- D-1..D-5: Generic OAuth with state+PKCE, YouTube OAuth + Data API v3 + Analytics API live clients (unit-tested with respx fixtures) + mock mode, Redis token-bucket quota manager.
- D-6..D-11: Resumable initial sync, incremental sync, daily snapshot Celery tasks, metric availability map, Instagram OAuth/Insights behind `FEATURE_INSTAGRAM`, disconnect (revoke + keep/delete choice).
- C-6: CSV import with schema validation for YouTube and Instagram exports.
- D-12: Integration tests with recorded fixtures & failure cases (expired, revoked, quota, tenant isolation).
- J-4, J-5: Onboarding wizard (with Skip & TikTok "Coming soon") and Connections page (connect, reconnect, disconnect, sync, CSV upload).

Last completed task: M1 (B-1..B-9, B-11, C-1..C-5, J-1, J-2)
