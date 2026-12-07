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
| **M3 Analytics and diagnosis** | E-1 to E-10, J-6, J-7 | `done` | Findings with evidence/confidence, heatmaps, Dashboard & AI Analytics API data |
| **M4 Machine learning** | F-1 to F-13, F-14 guard | `done` | Chronological splits, leakage tests, beats baseline, data gates, model cards |
| **M5 GenAI and assistant** | G-1 to G-12, J-8, J-9 | `in_progress` | Grounding check, CI eval set, prompt-injection & cross-user tests, quota, multilingual |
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
M4 Machine learning complete and verified (34 backend tests, 6 frontend tests, 48 OpenAPI routes). Starting M5 (GenAI and assistant: G-1..G-12, J-8, J-9):
- G-1, G-2: Provider-agnostic LLM client (`fake` deterministic default + `anthropic`, `openai`, `gemini` HTTP adapters reading `LLM_MODEL_DEFAULT`/`LLM_MODEL_FAST` from env), retries, timeouts, per-user AI quota enforcement (`ai_usage`), and versioned prompt templates under `app/modules/genai/prompts/`.
- G-3..G-5, G-12: Grounded generators for titles, descriptions, tags, ideas, thumbnail tips, posting-time suggestions (from heatmap data with caveats), and weekly brief.
- G-6..G-10: Read-only Assistant tools scoped strictly to session `user_id`, streaming SSE/chunked responses, numeric grounding check + banned-claim filter (`guaranteed`, `go viral`, etc.), multilingual EN/HI/MR/Hinglish replies, and comment analysis with prompt-injection delimiting.
- G-11: 50+ case evaluation set (`backend/tests/eval/assistant.jsonl`) run in CI with `fake` provider.
- J-8, J-9: AI Assistant chat page (suggested data-driven questions, language selector, evidence chips, streaming) and Recommendations page (All / Title & Tags / Thumbnail / Description / Posting Time tabs with Use, Copy, Save to plan).

Last completed task: M4 (F-1..F-13, F-14 guard)
