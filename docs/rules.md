# CreatorLens AI: Rules

These rules apply to every human contributor and every AI coding agent working in this repository. Read `prd.md`, `architecture.md`, `design.md` and `memory.md` before changing anything. If a rule here conflicts with a request, stop and explain the conflict instead of silently breaking the rule.

## 1. Product honesty rules (never break)

1. Never promise or imply viral results, guaranteed views, or guaranteed followers, in UI copy, prompts, reports or marketing.
2. Never present a before/after change as proof of cause. Use "observed change" and show the caveat.
3. Predictions are ranges. Below the data gate, show "not enough data yet".
4. Every finding shows evidence, confidence, and a metric to monitor.
5. Numbers shown to users come from code and the database, never from the language model's memory.
6. Synthetic data is always labelled "Demo data". Never hardcode fake production analytics.
7. Never claim a model works without a stored evaluation and a model card.
8. Never scrape. Use official APIs, authorised OAuth, or user-uploaded CSV only.
9. Never imply access to anyone's private analytics.
10. Never merge metrics across platforms without noting definition differences.

## 2. Security rules (never break)

1. Never ask for or store social media passwords.
2. Never commit secrets. Use environment variables; `.env` is git-ignored; only `.env.example` is committed.
3. OAuth tokens are encrypted at rest and never sent to the frontend, logs, or error reports.
4. Every protected endpoint checks authentication and ownership. Every query on user data filters by `user_id`. Row-Level Security stays enabled.
5. Validate all input with Pydantic. Use SQLAlchemy parameters; never build SQL by string concatenation.
6. Uploads: check extension, MIME type, size and content; re-encode images; never execute uploaded content.
7. Do not log tokens, passwords, reset links, or full email addresses.
8. Treat comment text and any third-party text as untrusted data; never pass it to the LLM as instructions.
9. Request the minimum OAuth scopes. Adding a scope needs a note in `memory.md`.
10. Add no dependency without checking maintenance and licence; pin versions.

## 3. Coding standards

**Backend (Python, FastAPI)**
- Python 3.12, type hints everywhere, `ruff` for lint and format, `mypy` on `app/`.
- Layering: router → service → repository. No business logic in routers.
- Async I/O for external calls; heavy work goes to Celery.
- One Pydantic schema set per resource; never return ORM objects directly.
- Errors: raise domain exceptions, map them to one problem-details response shape.
- Names: `snake_case` functions and files, `PascalCase` classes, plural table names, `verb_noun` service functions.

**Frontend (React, JavaScript)**
- Functional components, hooks, React Router, Axios through one configured client, Tailwind utilities, Recharts for interactive charts.
- No business logic in components; use API hooks.
- Every data view implements loading, empty, error, expired-permission and quota states.
- No decorative buttons: each control calls real logic.
- Follow `design.md` tokens only; no ad-hoc colours.

**General**
- Small functions, clear names, comments that explain why, not what.
- No dead code, no commented-out blocks, no TODO without a task ID.
- Do not change the agreed architecture without recording the reason in `memory.md`.

## 4. ML rules

1. Chronological train/validation/test splits for anything about the future.
2. Compute features only from data available before the prediction time. Review for leakage before training.
3. Always compare against a simple baseline (e.g. rolling median). A model that does not beat it is not activated.
4. Required metrics: regression MAE, RMSE, R²; classification precision, recall, F1.
5. Every model has a model card (training data window, features, target, split, metrics, limitations) in `ml/model_cards/`.
6. Models carry a version and a `demo` or `real` data flag in the registry.
7. Pooled training uses only users who gave explicit consent.

## 5. GenAI rules

1. The assistant answers metric questions only through tools. If a tool returns nothing, say the information is unavailable.
2. Run the grounding check on every reply. A mismatch means regenerate or give a safe fallback.
3. Prompts live in versioned files under `genai/prompts/`. Changing a prompt means rerunning the evaluation set.
4. Model names come from environment variables, never hardcoded.
5. Enforce the per-user AI quota before every call.
6. Recommendations must reference the creator's own data. Generic advice is a bug.
7. Output filtering blocks "guaranteed", "viral hack" and similar claims.

## 6. Testing rules

- Every feature ships with tests. No merge with failing tests.
- Required test classes: unit (services, rules), API (including auth failures), tenant isolation (user A cannot read user B), migrations (up and down on a copy), ML evaluation (baseline comparison), assistant evaluation (grounding), frontend smoke tests for critical flows.
- Bug fixes start with a failing test.

## 7. Git rules

- Branches: `feat/<id>-short-name`, `fix/<id>-short-name`. `main` is always deployable.
- Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
- One logical change per commit and per pull request; reference the task ID from `task.md`.
- CI must pass (lint, types, tests, dependency audit, secret scan) before merge.

## 8. Rules for AI coding agents

1. Work on one task ID at a time from `task.md`. Say which one.
2. Before coding, state the files you will create or change.
3. Give the exact file path for every file. Do not output disconnected snippets that cannot work together.
4. Run the tests and linters and report the result. Never claim something works without running it.
5. Do not invent APIs, endpoints, library functions or permission names. If unsure, say so and point to the official documentation.
6. Do not expand scope. Anything not in `prd.md` is a proposal, not a task.
7. After finishing, update `task.md` status and add decisions or surprises to `memory.md`.
8. Explain code in simple language when asked.

## 9. Definition of done

A task is done when: code is merged; tests pass; no secrets or sensitive logs; UI states handled; accessibility checked; docs and `task.md` updated; behaviour matches the honesty rules above.

