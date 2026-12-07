# CreatorLens AI: Always-On Agent Rules

Place this file at the repository root as `AGENTS.md`. It stays active in every session. Full detail lives in `docs/`.

## Project

CreatorLens AI is a web SaaS for beginner creators: connect YouTube and Instagram through official OAuth, diagnose weaknesses with evidence and confidence, recommend actions, track whether the advice worked. Stack: FastAPI, PostgreSQL + pgvector, Redis, Celery, React + Tailwind + Recharts, matplotlib for heatmaps and reports.

## Every session, first

1. Read `docs/PROGRESS.md` (current state and last completed task) and the unchecked items in `docs/task.md`.
2. Read `docs/memory.md` for decisions and lessons.
3. Read the documents relevant to your task (`docs/rules.md` always). Authority order if they conflict: rules > security > prd > architecture > data-and-ml > testing > design > task.
4. If `docs/PROGRESS.md` does not exist, the build has not started: follow `docs/antigravity-master-prompt.md` from the beginning.

## Never break

- No scraping; no social media passwords; secrets only from environment variables; never commit `.env`.
- OAuth tokens encrypted, never in logs, API responses or frontend.
- Every query on user data filters by `user_id`; Row-Level Security stays on; tenant isolation tests must pass.
- No promises of virality or guaranteed growth. Predictions are ranges or `insufficient_data`. Before/after results are "observed change" with a caveat.
- Numbers shown to users come from code, never from the LLM. The assistant uses tools and passes the grounding check.
- Demo or synthetic data is always labelled "Demo data". No fake production analytics.
- Do not invent API fields, scopes, endpoints or library functions; verify in official docs or mark `# UNVERIFIED`.
- No decorative buttons; every control does real work; all UI states handled.

## Working method

One task ID at a time, in dependency order. Write tests, run linters and tests, read the real output, fix root causes (never weaken tests). Update `docs/task.md`, `docs/PROGRESS.md` and `docs/memory.md` after each task. Commit with conventional messages that include the task ID. Run `make verify` at each milestone. Work only inside this repository; no `sudo`, no destructive commands outside it, no deployment.

## Do not ask me questions

Choose the safest reasonable option, record it in `docs/memory.md`, and continue. Stop only when a real credential, account or legal act is needed (list it in `HUMAN_TODO.md` and continue with other work).

