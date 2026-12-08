# CreatorLens AI: Project Memory

This file is the project's long-term context. Humans and AI coding agents read it at the start of every session and update it at the end. Keep it short, factual and current. Do not store secrets, tokens or personal data of users here.

## 1. Project in one paragraph

CreatorLens AI is a web SaaS for beginner and growing creators. It connects their own YouTube and Instagram accounts through official OAuth, stores historical analytics, diagnoses weaknesses with evidence and confidence, recommends actions using real ML and a grounded GenAI assistant, and then measures whether the advice worked. Workflow: Detect → Explain → Recommend → Learn → Experiment → Measure. It never promises virality.

## 2. Source documents

| File | Purpose |
|---|---|
| `prd.md` | What we build and why |
| `architecture.md` | How it is built; schema; APIs; ML and GenAI design |
| `design.md` | Visual and content design rules |
| `rules.md` | Rules for contributors and AI agents |
| `task.md` | Work items and dependency order |
| `build.md` | Local setup and build commands |
| `environment.md` | Variables and secrets |
| `deployment.md` | Hosting, CI/CD, monitoring, backups |
| `release-checklist.md` | Go / no-go gates |
| `rollback.md` | Rollback and incident response |
| `security.md` | Threat model, data lifecycle, security test checklist |
| `testing.md` | Test layers, must-have tests, assistant evaluation set |
| `data-and-ml.md` | Data sources, data gates, features, evaluation, model cards |
| `agent-prompt.md` | Kickoff prompt for the AI coding tool |

## 3. Locked decisions

| ID | Decision | Date | Reason |
|---|---|---|---|
| D1 | Modular monolith (FastAPI) plus Celery worker | | Solo build, simple operations |
| D2 | PostgreSQL 16 with pgvector; Redis for cache and queue | | Fewer moving parts |
| D3 | React (JavaScript), Tailwind, Recharts, Axios, React Router | | Matches the specification |
| D4 | Matplotlib for heatmaps and PDF-report charts (Figure API) | | Right tool for static output |
| D5 | Assistant uses tool calling over metrics; embeddings only for text | | Exact numbers required |
| D6 | Statistical baselines first; ML must beat them | | Tiny per-creator data |
| D7 | Official APIs and OAuth only; no scraping | | Policy and trust |
| D8 | Expand/contract migrations | | Safe rollbacks |
| D9 | Instagram and benchmarking behind feature flags | | External approvals |
| D10 | One overall v1.0 release (no staged public releases); work ordered by dependency in `task.md` | | Owner's decision |
| D11 | Local multilingual embedding model, provider-agnostic LLM client | | Hindi and Marathi support, no lock-in |

## 4. Open decisions

- Hosting provider (managed platform versus VPS — Render blueprint + Docker Compose provided; user chooses at deploy time).
- LLM provider and model names (set through environment variables; `fake` default offline).
- Pricing tiers and billing provider.

## 4a. Resolved Conflicts & Decisions (Autonomous Build)

- **Brand name**: Resolved conflict between `mockup.png`/`design.md` ("CreatorWise") and `prd.md` ("CreatorLens AI"). Locked to **CreatorLens AI** via `PRODUCT_NAME` constant in backend and frontend.
- **UI Rebuild Spec & Reference**: `docs/ui-spec.md` and `docs/ui-reference/` were absent in the repository, so `docs/design.md` (exact tokens, honesty/mockup corrections section 10), `docs/mockup.png` (9-screen visual layout reference), and `docs/rules.md` serve as the authoritative UI rebuild spec.
- **Heatmap module path**: `docs/creatorlens_heatmaps.py` header mentions `backend/app/services/charts/heatmaps.py`, whereas `docs/architecture.md` section 3 specifies `backend/app/modules/reports/` under `backend/app/modules/`. Authority order (`architecture.md` > helper header) places it at `backend/app/modules/reports/heatmaps.py`.
- **Git branch naming**: `docs/rules.md` mentions `feat/<id>-short-name`, while `antigravity-master-prompt.md` specifies `build/m<number>-<name>` per milestone. Using `build/m<number>-<name>` per master prompt, referencing task IDs in every commit message.
- **Google Sign-In (`B-10`)**: Implemented behind `FEATURE_GOOGLE_SIGNIN=false` after core M6 tasks per master prompt section 5.
- **OAuth minimum scopes recorded**:
  - YouTube: `https://www.googleapis.com/auth/youtube.readonly`, `https://www.googleapis.com/auth/yt-analytics.readonly`
  - Instagram (behind `FEATURE_INSTAGRAM=false`): `instagram_basic`, `instagram_manage_insights`, `pages_show_list` (`# UNVERIFIED against live API`)

## 5. Current status

| Area | Status |
|---|---|
| Documents (this set) | Complete |
| UI mockup | Exists (9 pages); needs the corrections listed in `design.md` section 10 |
| Heatmap module | `creatorlens_heatmaps.py` written and tested with demo data |
| Code | M0..M7 complete & verified (all code modules, tests, security checklist, Dockerfiles, CI, and UI views) |
| Google verification | Pending user action (`HUMAN_TODO.md`) |
| Meta app review | Pending user action (`HUMAN_TODO.md`) |

Update this table whenever something changes.

## 6. Constraints to remember

- YouTube sensitive scopes need Google verification; unverified apps are limited to test users.
- YouTube and Meta APIs have quotas and permission rules; check current documentation instead of assuming.
- Instagram insights need professional accounts and approved permissions.
- Many beginner channels have little history, so ML is gated by minimum data.
- Synthetic data is for development only and is always labelled.
- Public benchmarking data excludes anyone's private analytics.

## 7. Conventions

- Branches `feat/<task-id>-name`; conventional commits; reference task IDs.
- Python 3.12, ruff, mypy; React functional components; design tokens only.
- API prefix `/api/v1`; consistent problem-details errors.
- Model names, secrets and URLs come from environment variables.
- Tests required for every feature; bug fixes start with a failing test.

## 8. Glossary (use these words consistently)

| Term | Meaning |
|---|---|
| Finding | A diagnosed problem with evidence, possible cause, confidence, action and metric to monitor |
| Recommendation | An action suggested to the creator, tracked through its lifecycle |
| Outcome | Measured change after a recommendation, with a caveat |
| Facts layer | Deterministic metrics and findings computed by code; the only source of numbers |
| Grounding check | Verification that numbers in an AI reply match tool results |
| Data gate | Minimum data needed before a model prediction is shown |
| Demo data | Synthetic data, always labelled |
| Snapshot | Append-only record of metrics at a point in time |

## 9. Change log

Add newest first.

| Date | Change | Who |
|---|---|---|
| 2026-12-08 | Rebuilt UI design system (`Primitives`, `DataDisplay`, `StateViews`, `Sidebar`, `TopBar`, SVG compositions, `/design-system`), updated all screens, fixed 390px overflow & icon tints via Playwright Visual QA (`docs/ui-qa/REPORT.md`) | Build Agent |
| 2026-12-07 | Audited codebase: SQL window-function snapshot query, O(N) short/long split, outcome baseline slicing & upsert fix, leaf-to-parent hard delete, DRY load probe | Build Agent |
| 2026-12-07 | Completed M7 Hardening, Landing/Settings UI, Security checklist (`S-01`..`S-21`), audits, load/backup scripts, and `FINAL_REPORT.md` | Build Agent |
| 2026-12-07 | Completed M6 Growth system (`H-1`..`H-11`, `C-7`, `B-10`, `J-10`..`J-12`) | Build Agent |
| | Created documentation set (prd, architecture, design, rules, task, build, environment, deployment, release-checklist, rollback, memory) | |

## 10. Lessons and surprises

Record anything that cost time or changed a plan, for example an API limitation, a failed approach, a security finding.

- Frontend tests importing `LoadingState` instead of `LoadingSkeleton` triggered React ErrorBoundary; checked component exports first and fixed all M6 pages.
- `get_channel_content_items` returns newest-first, so prior-baseline slicing in `outcomes.py` needed `[:6]` instead of `[-6:]` to compare against the most recent pre-change uploads.

## 11. How to update this file

At the end of each work session: update status, add any new decision with its reason, move resolved items out of open decisions, and note lessons. Keep entries short and dated.

