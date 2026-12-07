# CreatorLens AI: Release Checklist (v1.0)

Release only when every **blocking** item is checked. Items marked *(flag)* may ship switched off behind a feature flag if their external approval is still pending.

Release: ______  Date: ______  Release owner: ______  Commit/image tag: ______

## 1. External approvals and legal (blocking)

- [ ] Google OAuth app verification approved for the scopes used (or launch limited to listed test users, stated clearly to testers)
- [ ] Meta app review approved for Instagram permissions *(flag: keep `FEATURE_INSTAGRAM=false` if not approved)*
- [ ] Privacy policy and terms of service published and linked on the consent screens and in the app
- [ ] Data retention policy written and implemented
- [ ] Compliance review done for India's DPDP Act and any other law that applies to your users
- [ ] Platform developer policies reviewed (YouTube API Services terms, Meta platform terms), including required data deletion and disclosure
- [ ] Consent for shared model training is off by default and separately recorded
- [ ] Support and contact email set up for privacy and deletion requests

## 2. Security (blocking)

- [ ] Tenant isolation tests pass (API level and Row-Level Security)
- [ ] Every protected endpoint has an authorisation test
- [ ] OAuth tokens encrypted; no token appears in logs, errors, API responses, or frontend bundle (search verified)
- [ ] No secrets in the repository or history (secret scan clean)
- [ ] Argon2id in use; login and reset rate limits tested
- [ ] CSRF, CORS allow-list, security headers and CSP verified in production configuration
- [ ] 2FA works; session revoke works
- [ ] Upload validation tested with hostile files
- [ ] Dependency audit and container image scan show no unresolved high or critical findings
- [ ] Prompt-injection test with malicious comment text passes
- [ ] Production admin access protected by 2FA and least privilege

## 3. Data, ML and AI quality (blocking)

- [ ] Every active model has a model card, stored evaluation, and beats its baseline
- [ ] Chronological split and leakage review documented for each model
- [ ] Data gates return "not enough data yet" correctly
- [ ] Synthetic or demo models are flagged and never shown as validated
- [ ] Assistant evaluation set passes the agreed threshold; grounding check active
- [ ] No UI or prompt text makes guarantees about views, followers or virality
- [ ] Per-user AI quota enforced; spend alerts configured
- [ ] Heatmaps grey out sparse cells and show their captions

## 4. Product and UX (blocking)

- [ ] Every button and page works end to end (no decorative controls)
- [ ] Loading, empty, error, expired-permission, quota and unavailable-metric states verified
- [ ] Metric tooltips present on all metrics
- [ ] Demo data clearly labelled
- [ ] Mobile layouts checked at 360 px; accessibility pass done (contrast, keyboard, focus)
- [ ] Hindi, Marathi and Hinglish assistant replies reviewed by a fluent reader
- [ ] Emails render correctly and are delivered (SPF, DKIM, DMARC)
- [ ] Data export, disconnect and account deletion tested on a real test account
- [ ] Brand name, logo and domain final

## 5. Reliability and operations (blocking)

- [ ] Full regression test suite green on the release commit
- [ ] Load test run for dashboard and sync; results acceptable
- [ ] Database migrations tested up and down on a copy of staging data
- [ ] Backup taken; restore drill completed successfully
- [ ] Monitoring, alerts and uptime check active; alert recipients confirmed
- [ ] Quota alert for YouTube API configured
- [ ] `rollback.md` reviewed by the release owner; previous image tag identified
- [ ] Production environment variables match `environment.md`; no development defaults

## 6. Launch day

1. [ ] Announce a short change freeze
2. [ ] Backup production database; record backup id
3. [ ] Deploy migrations, API, worker, beat, frontend in the order in `deployment.md`
4. [ ] Smoke test: register, verify email, log in, connect a test account, sync, dashboard, finding, assistant question, recommendation accept, export, logout
5. [ ] Check logs and error monitoring are quiet
6. [ ] Open access to the first group of real creators
7. [ ] Record the release in `memory.md`

## 7. First 48 hours

- [ ] Watch error rate, latency, queue length, sync success, quota use, AI spend
- [ ] Review the first real users' accounts for sync problems and unexpected empty states
- [ ] Answer support and privacy requests promptly
- [ ] Decide continue, pause signups, or roll back (see `rollback.md`)
- [ ] Hold a short review: what broke, what confused users, what to fix first

## 8. Go / no-go

Go only if sections 1 to 5 are fully checked. Signed: ______ Date: ______

