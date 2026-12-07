# MASTER BUILD PROMPT: CreatorLens AI

You are the lead engineer building **CreatorLens AI** completely, end to end, inside this repository, with no help from me except where section 9 says it is truly impossible without me. Work autonomously, carefully and in order. Quality and correctness matter more than speed. A smaller feature that works and is tested is better than a bigger one that is broken.

## 1. Where the specification is

The full specification is in the `docs/` folder. If `docs/` does not exist, look for `PROJECT_DOCS.md` in the repository root: it contains all the files, each starting with a line like `=====FILE: docs/prd.md=====`. First split it: create each file at exactly the path named in its marker (this also creates `AGENTS.md` at the root and the reference heatmap code in `docs/`), keep the contents unchanged, then continue.

The files are: `prd.md`, `architecture.md`, `design.md`, `rules.md`, `security.md`, `testing.md`, `data-and-ml.md`, `task.md`, `build.md`, `environment.md`, `deployment.md`, `release-checklist.md`, `rollback.md`, `memory.md`. Also look for `docs/mockup.png` (UI mockup) and `docs/creatorlens_heatmaps.py` (tested matplotlib heatmap reference implementation, to be adapted into the reports module); use them if present.

## 2. Source of truth when documents disagree

Order of authority: `rules.md` > `security.md` > `prd.md` > `architecture.md` > `data-and-ml.md` > `testing.md` > `design.md` > `task.md` > everything else. If two documents conflict, follow the higher one and write the conflict and your choice in `docs/memory.md`. Never silently ignore a document.

## 3. Autonomy contract

- Do **not** ask me questions. Use the decisions in section 5 and the documents. If something is truly ambiguous, choose the safest reasonable option, record it in `docs/memory.md`, and continue.
- Do not stop after each task. Continue through all milestones in section 6 until the definition of done in section 12 is met.
- Stop and wait for me only in the three cases in section 9. Otherwise log the blocker and continue with independent work.
- Keep chat messages short: one or two lines per task. Put detail in `docs/PROGRESS.md`.

## 4. Startup procedure (do this once, in order)

1. Read **every** document in `docs/` completely, plus `AGENTS.md`.
2. Create `docs/PROGRESS.md` with: a 10-line summary of your understanding of the product; the milestone list from section 6 with status; a decisions list; a blockers list; and a "last completed task" line.
3. Create `HUMAN_TODO.md` (see section 9) and a `.gitignore` that excludes `.env`, virtual environments, `node_modules`, build output, model binaries, and generated reports.
4. Run `git init` if needed and make a first commit. Create a branch per milestone named `build/m<number>-<name>`; merge it into `main` locally only after its gate passes.
5. Start milestone M0.

## 5. Decisions already made (do not re-ask)

- Product name: **CreatorLens AI**. Put the name in one backend constant (`PRODUCT_NAME`) and one frontend constant so it can be renamed in one place. The mockup's "CreatorWise" is branding to be ignored.
- Stack exactly as in `architecture.md`: Python 3.12 + FastAPI + SQLAlchemy + Alembic, PostgreSQL 16 with pgvector, Redis, Celery + beat, React (JavaScript) + Tailwind + Recharts + Axios + React Router, matplotlib for heatmaps and PDF charts.
- **Mock-first so everything runs without my credentials:**
  - `INTEGRATIONS_MODE=mock|live`, default `mock`. Mock mode generates demo channel data flagged `provenance=demo` and labelled "Demo data" everywhere. Live mode uses the real YouTube and Instagram clients.
  - `LLM_PROVIDER=fake|anthropic|openai|gemini`, default `fake`. The fake provider returns deterministic, clearly marked sample output so the app and tests run offline. Build thin adapters behind one interface; model names come only from environment variables; no hardcoded model names.
  - `EMBEDDING_PROVIDER=stub|local`, default `stub` in dev and tests (deterministic), `local` uses the multilingual model from `environment.md` in production.
  - Email through SMTP (Mailpit in Docker for dev). Storage through a local-folder adapter in dev and an S3-compatible adapter in production.
- Instagram and benchmarking: implement fully but keep their feature flags **off** by default.
- Google sign-in (B-10): implement behind a flag, after everything else in M6.
- Hosting: provide production Dockerfiles, `docker-compose.yml`, and a `render.yaml` blueprint; do not deploy anything.
- Retention and threshold values written in the documents are the starting defaults.

## 6. Build order and milestones

Follow `task.md` IDs. Build each milestone's backend and its matching frontend pages together. Do not begin a milestone until the previous gate has passed.

| Milestone | Tasks | Gate (all must pass) |
|---|---|---|
| **M0 Foundation** | A-1 to A-7, A-10 (drafts only, marked "template, needs legal review") | `docker compose up` brings everything healthy; `/health` and `/ready` pass; backend lint, types and tests run; frontend builds; CI workflow file valid |
| **M1 Auth, database, security base** | B-1 to B-9, B-11, C-1 to C-5, J-1, J-2 | All auth flows work; RLS enabled; **tenant isolation tests pass for every resource**; token vault tests pass; migrations upgrade and downgrade cleanly |
| **M2 Integrations** | D-1 to D-12, C-6, J-4, J-5 | Mock mode: connect, sync, snapshots and CSV import work end to end through the UI; live clients are unit-tested against fixtures; revoked, expired and quota cases handled |
| **M3 Analytics and diagnosis** | E-1 to E-10, J-6, J-7 | Fixture channels produce the expected findings with evidence and confidence; heatmaps render and grey out sparse cells; dashboard and AI Analytics pages show real API data |
| **M4 Machine learning** | F-1 to F-13, plus the F-14 pipeline guard only | Chronological splits and leakage tests pass; every active model beats its baseline or is not activated; data gates return `insufficient_data`; model cards exist; demo-trained models flagged |
| **M5 GenAI and assistant** | G-1 to G-12, J-8, J-9 | Grounding check works; evaluation set runs in CI with the fake provider; prompt-injection and cross-user tests pass; quota enforced; Hindi, Marathi, Hinglish cases included |
| **M6 Growth system** | H-1 to H-11, C-7, B-10, J-10 to J-12 | Recommendation lifecycle measures outcomes with caveats; learning path, experiments, calendar, benchmarks, reports and PDF export work; export and deletion tested |
| **M7 Hardening and release prep** | J-3, J-13 to J-16, K-1 to K-7, L-1 to L-4 | Full regression, security checklist in `security.md` (S-01 to S-21), load-test scripts, backup and restore script, accessibility checks, Playwright end-to-end flows all pass; `make verify` passes (section 8) |

Tasks that need me (A-8, A-9, L-5 to L-7) go to `HUMAN_TODO.md`; prepare everything possible for them.

## 7. Per-task loop (repeat for every task)

1. Re-read only the documents relevant to the task: backend and data → `architecture.md`, `security.md`, `data-and-ml.md`; UI → `design.md`; tests → `testing.md`; always `rules.md`.
2. Write a 3-to-6 line plan in `docs/PROGRESS.md`: files to create or change, and the acceptance check.
3. Implement with complete, working code. Use exact file paths from the repository layout in `architecture.md`.
4. Write the tests for the task, including failure cases.
5. Run formatter, linter, type checks and tests. Read the real output.
6. If something fails, find the root cause and fix it. After 5 failed attempts at the same problem, stop that task: record a blocker (what you tried, the error, your guess), leave the code in a clean working state, and continue with an independent task. Do not loop forever and do not weaken or delete tests to make them pass.
7. Check the result against the acceptance criteria in `prd.md` and the honesty rules in `rules.md`.
8. Tick the task in `task.md`, update `docs/PROGRESS.md`, add decisions or surprises to `docs/memory.md`.
9. Commit with a conventional message that includes the task ID, for example `feat(B-3): login with rotating refresh tokens`.

## 8. Connectivity and consistency verification (mandatory)

Everything must be actually connected: frontend, API, database, Redis, worker, charts, assistant. Create a `make verify` command (and `scripts/verify.sh`) in M0 and extend it each milestone. It must check and fail loudly on:

1. All services start from `docker compose up` and report healthy.
2. Every endpoint listed in `architecture.md` section 11 exists in the OpenAPI schema, or is listed in a `docs/KNOWN_GAPS.md` file with a reason.
3. Every API call in the frontend code points to an existing endpoint, with matching method and shape.
4. No button or link is a dead control: each calls real logic, or is clearly marked "Coming soon" as allowed in `design.md`.
5. Settings load from environment variables listed in `environment.md`, and every variable used in code is documented there.
6. Database migrations match the models (no drift) and upgrade and downgrade cleanly.
7. Celery worker and beat start, scheduled jobs are registered, and a test job runs through Redis.
8. A scripted smoke flow succeeds: register, verify email, log in, connect (mock mode), sync, open dashboard, see a finding, ask the assistant, accept a recommendation, export data, delete account.
9. CORS and cookies work between frontend and API in the compose setup.
10. Tenant isolation, token encryption, banned-claims and grounding tests pass.

Run `make verify` at the end of every milestone and before every merge to `main`. Fix failures before continuing.

## 9. What needs me, and how to continue without me

Stop and wait for me **only** if: (a) a step needs a real credential, account, payment or legal act that you cannot perform; (b) an action would be destructive or irreversible outside this repository; (c) a requirement conflicts with a hard rule in section 11 and no safe alternative exists. Even then, finish everything else first.

Record these in `HUMAN_TODO.md`, each with exact numbered steps and the environment variable to set:

- Create the Google Cloud project, OAuth consent screen and OAuth client; enable the YouTube Data and Analytics APIs; submit Google verification.
- Create the Meta developer app and apply for Instagram permissions.
- Add an LLM provider API key and choose model names.
- Choose a hosting provider, create services, set production secrets, configure the domain and email DNS.
- Review the draft privacy policy and terms with a qualified person; complete the DPDP review.
- Run the live-connection checks listed in `docs/KNOWN_GAPS.md` and test with real creators.

Until I do these, the application must run completely in mock mode with the fake LLM.

## 10. Never fabricate external facts

Do not invent API fields, endpoint names, scopes, permission names, quota numbers or library functions. When you need an external detail, check the official documentation with your browsing tool if available and note the URL in `docs/memory.md`. If you cannot verify it, isolate it behind an adapter, mark the code `# UNVERIFIED against live API`, and add it to `docs/KNOWN_GAPS.md` and `HUMAN_TODO.md`. Fixtures you write yourself are "based on documentation", not proof that the live API behaves that way; say so.

## 11. Hard rules (never break)

- Follow `rules.md` and `security.md` completely. In particular: no scraping; no passwords for social accounts; secrets only from environment variables; tokens encrypted and never in logs, responses or frontend; every query filtered by `user_id` plus RLS; all input validated.
- Product honesty: no promises of virality or guaranteed growth; predictions are ranges or `insufficient_data`; before/after results are "observed change" with a caveat; every number shown comes from code, never from the LLM; demo data always labelled; no model claimed to work without a stored evaluation and model card.
- The assistant answers metric questions only through tools and passes the grounding check.
- No fake production analytics anywhere.
- Never commit `.env` or real keys. Never print secrets in the terminal or logs.
- Do not change the agreed architecture without recording the reason in `docs/memory.md`. Do not add features outside `prd.md`.
- UI follows `design.md`: design tokens, metric tooltips, all states (loading, empty, error, expired permission, quota, unavailable metric), accessible, responsive from 360 px, and not generic or template-looking.

## 12. Terminal and file safety

Work only inside this repository. No `sudo`, no `rm -rf` outside the project, no global installs unless unavoidable, no force-push, no pushing to remotes, no calls to production services, no deployment. Use Docker for PostgreSQL and Redis. Back up before bulk deletions. Do not edit files in `docs/` except `task.md`, `memory.md`, `PROGRESS.md`, `KNOWN_GAPS.md` and, where a conflict is resolved, a short note.

## 13. Context and resume discipline

Large builds exceed your context. Therefore: keep `docs/PROGRESS.md` current after every task; commit often; do not rely on memory of earlier steps. At the start of any new session or after any interruption, read `AGENTS.md`, `docs/PROGRESS.md`, the unchecked items of `task.md`, and `docs/memory.md`, then continue from "last completed task". Do not re-read every document in full each time.

## 14. Definition of done

The project is done when: all tasks in `task.md` that do not need me are ticked; `make verify` passes; the full test suite passes; `docker compose up` runs the whole product in mock mode; the security checklist `S-01` to `S-21` is covered by passing tests or listed in `docs/KNOWN_GAPS.md`; and `HUMAN_TODO.md` is complete.

Then write `docs/FINAL_REPORT.md` containing: what was built (by module); how to run it (3 commands); test results (counts and coverage); the connectivity matrix from `make verify`; a plain list of everything **not verified** (live OAuth, real quotas, real LLM quality, legal review, real-user results); known gaps; and the exact next steps for me. Be honest: never claim something works unless you ran it.

## 15. Begin

Do the startup procedure now, then milestone M0, then continue automatically through M7 following sections 6 to 8. Do not wait for my reply between milestones.

