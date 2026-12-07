# CreatorLens AI: Security and Threat Model

Controls are defined in `architecture.md` section 9. This file says what we are defending against and how each control is verified. Retention periods and thresholds below are proposed starting values; confirm them with legal advice before launch.

## 1. Assets worth protecting

| Asset | Why it matters |
|---|---|
| OAuth refresh and access tokens | Grant read access to creators' accounts |
| Creators' analytics and content history | Private business data |
| Account credentials and sessions | Account takeover |
| Email addresses and profile data | Personal data under privacy law |
| LLM and cloud keys | Cost and data exposure |
| Model files and prompts | Product integrity |

## 2. Who might attack

Anonymous internet users (credential stuffing, scanning); a logged-in user trying to read another user's data; a malicious commenter or video owner whose text reaches the assistant; a compromised dependency; an insider or leaked secret; abuse of AI quotas.

## 3. Threats and mitigations

| # | Threat | Mitigation | Verified by |
|---|---|---|---|
| T1 | Cross-tenant data access (IDOR) | `user_id` on every query, ownership checks, PostgreSQL Row-Level Security | S-01, S-02 |
| T2 | Token theft from database | AES-GCM/Fernet encryption, keys outside the database, key id for rotation | S-03 |
| T3 | Token leak through logs, errors or API | Log scrubbing, response schemas that exclude secrets, no tokens in frontend | S-04 |
| T4 | Credential stuffing and brute force | Argon2id, rate limits, lockout backoff, breached-password check, optional 2FA | S-05 |
| T5 | Session theft | httpOnly Secure SameSite cookies, refresh rotation, reuse detection, session revoke | S-06 |
| T6 | CSRF | CSRF tokens on state-changing requests, SameSite cookies | S-07 |
| T7 | XSS | React escaping, no `dangerouslySetInnerHTML` on user text, CSP, sanitised report text | S-08 |
| T8 | SQL injection | SQLAlchemy parameters only, no string-built SQL | S-09 |
| T9 | OAuth flow attacks | State and PKCE, exact redirect URIs, short-lived state, minimum scopes | S-10 |
| T10 | Malicious uploads | Type, size and content checks, image re-encoding, CSV schema validation, no execution | S-11 |
| T11 | Prompt injection through comments, titles or descriptions | Treat third-party text as data, delimit it, tools are read-only and scoped to the current user, output filtering | S-12 |
| T12 | Assistant leaks another user's data | Tools take `user_id` from the session, never from model output; retrieval queries filtered by user | S-13 |
| T13 | Ungrounded or harmful AI claims | Grounding check, banned-claim filter, evaluation set | S-14 |
| T14 | Cost abuse | Per-user AI quota, rate limits, request size limits, spend alerts | S-15 |
| T15 | Vulnerable dependencies | Pinned versions, `pip-audit`, `npm audit`, Dependabot, image scan | S-16 |
| T16 | Secret committed to Git | Secret scanning in CI and pre-commit, rotation procedure in `environment.md` | S-17 |
| T17 | Misconfigured CORS or headers | Allow-list, HSTS, CSP, security headers checked in tests | S-18 |
| T18 | Data left behind after deletion or disconnect | Deletion jobs, token revocation at provider, retention purge | S-19 |
| T19 | Poisoned shared training data | Pooled training only with consent; outlier checks; no user text in training | S-20 |
| T20 | Report or export link guessing | Signed, expiring URLs; ownership check | S-21 |

## 4. Authentication and session details

- Passwords: minimum length, breached-password check, no composition tricks; Argon2id with tuned parameters.
- Access token short-lived, refresh token rotating; reuse of an old refresh token revokes the whole session family.
- Password reset links are single-use, short-lived, hashed in the database, and never logged.
- Email verification required before connecting accounts.
- 2FA recovery codes stored hashed.

## 5. OAuth rules

- Request the minimum scopes; record each in `memory.md`.
- Validate `state`; use PKCE where supported; register exact redirect URIs.
- On disconnect: revoke at the provider, delete tokens immediately, stop jobs, and then keep or delete synced data according to the user's choice.
- On provider error `invalid_grant` or revoked access: mark the account expired and ask the user to reconnect; do not retry endlessly.
- Respect platform terms for stored data, refresh intervals and deletion.

## 6. Data lifecycle (proposed defaults)

| Data | Retention |
|---|---|
| OAuth tokens | Until disconnect or account deletion |
| Synced analytics snapshots | While the account is active; deleted within 30 days of account deletion or on user request |
| Chat history | User can delete; auto-delete after a set period (suggest 12 months) |
| Audit logs | Fixed period (suggest 12 months), no sensitive content |
| Backups | Rolling (14 to 30 days); deleted users disappear from backups on expiry, which the privacy policy must state |
| Application logs | Short (suggest 30 days), scrubbed |
| Uploads | Deleted after processing unless the user keeps them |

Rights supported: access and export, correction, deletion, withdrawal of consent, disconnect. Shared model training is off by default and separately consented.

## 7. Security test checklist (feeds `release-checklist.md`)

- [x] S-01 to S-02: user A cannot read or modify user B's resources through any endpoint, including by guessing ids; RLS blocks direct queries without the user context (tenant isolation verified in API tests; live PostgreSQL RLS execution logged in `docs/KNOWN_GAPS.md` KG-1)
- [x] S-03: tokens in the database are ciphertext; rotation job works
- [x] S-04: grep of logs, error output and API responses finds no token patterns
- [x] S-05 to S-07: brute-force, session reuse and CSRF tests pass
- [x] S-08 to S-09: XSS and injection payload tests pass
- [x] S-10: tampered `state` and redirect URI are rejected
- [x] S-11: oversized, mislabelled and malicious files are rejected
- [x] S-12 to S-14: injection strings in comments do not change assistant behaviour; cross-user questions are refused; ungrounded numbers are caught
- [x] S-15: quota stops further calls
- [x] S-16 to S-18: scans clean (`pip-audit` & `npm audit` = 0 vulns); security headers present
- [x] S-19: deletion and disconnect remove data and revoke tokens
- [x] S-20 to S-21: consent gate and signed-link expiry verified

Run before every release; add a test for every vulnerability found later.

