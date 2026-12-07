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
| **M2 Integrations** | D-1 to D-12, C-6, J-4, J-5 | `done` | Mock connect/sync/snapshots/CSV UI e2e; live clients unit-tested; error states |
| **M3 Analytics and diagnosis** | E-1 to E-10, J-6, J-7 | `in_progress` | Findings with evidence/confidence, heatmaps, Dashboard & AI Analytics API data |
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
M2 Platform integrations complete and verified (26 backend tests, 4 frontend tests, 27 OpenAPI routes, 19 frontend API calls). Starting M3 (Analytics and diagnosis):
- E-1..E-2, E-7: Deterministic `analytics` service (daily/weekly/monthly, period comparison, best/worst content, trend detection, Shorts vs long-form separation, separate per-platform definitions).
- E-3..E-6, E-8: `diagnosis` rules + stats engine (irregular uploads, low CTR, low retention + drop-off point, low engagement, declining views), evidence builder, confidence scoring, transparent health score breakdown, findings persistence & refresh.
- E-9: Adapt `docs/creatorlens_heatmaps.py` into `backend/app/modules/reports/heatmaps.py` and expose `/api/v1/charts/*` with per-user caching and sparse-cell greying.
- E-10: Fixture tests for steady/irregular/declining/low-CTR channels + tenant isolation + chart rendering.
- J-6, J-7: Dashboard page (overview KPIs, Recharts views trend, top content, health summary, quick actions) and AI Analytics page (Overview/YouTube/Instagram/Content/Audience tabs, Finding cards, health score modal/explanation, heatmaps).

Last completed task: M2 (C-6, D-1..D-12, J-4, J-5)
