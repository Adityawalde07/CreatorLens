# CreatorLens AI: Product Requirements Document (v1.0, full scope)

> Tagline: *Understand your content. Improve your strategy. Grow with confidence.*
> Positioning: *The creator tool that checks whether its own advice actually worked.*

## 1. Problem

Beginner creators publish content, see weak results, and do not know why. Existing tools (vidIQ, TubeBuddy, Metricool, Socialinsider, Social Blade, and YouTube Studio itself) show many numbers and many tools, but they rarely explain results in plain language, rarely show the evidence behind advice, and almost never measure whether the advice helped. Many creators quit before they find out what was wrong.

## 2. Solution

A web SaaS that connects a creator's own YouTube and Instagram accounts through official OAuth, stores historical analytics, and runs one loop:

**Detect → Explain → Recommend → Learn → Experiment → Measure**

Every finding shows its evidence and a confidence level. Every recommendation is tracked, and its outcome is measured afterwards. The product never promises virality, followers, or guaranteed results.

## 3. Target users

| Persona | Description | Main need |
|---|---|---|
| Asha, beginner YouTuber | 0-1,000 subscribers, 10-40 videos, unsure what analytics mean | "Tell me in simple words what is wrong and what to do this week." |
| Rohan, small Instagram creator | Posts Reels, inconsistent schedule, limited insight use | "What should I post, and when, based on my own results?" |
| Meera, small business owner | Runs the brand's social account, no analyst | "Weekly summary I can act on in 10 minutes." |

Also served: educational, gaming, technology and lifestyle creators; independent influencers. Primary language: English. Hindi, Marathi and Hinglish explanations are in scope for the assistant and weekly brief.

## 4. Goals and non-goals

**Goals:** beginner-first explanations; evidence-based diagnosis; personalised learning path; experiment logging with honest statistics; recommendation tracking with measured outcomes; secure, private, official-API-only data access.

**Non-goals:** auto-posting or editing videos; scraping; access to anyone's private analytics; guaranteed-growth claims; TikTok and Facebook (future); keyword-volume research at vidIQ scale; building our own A/B testing engine (we link to YouTube's native tests).

## 5. Principles (product honesty rules)

1. Separate **observed facts**, **possible causes**, **confidence**, and **recommended actions**.
2. Predictions are ranges with stated uncertainty. With too little data we say "not enough data yet".
3. Before-and-after comparisons are never presented as proof of cause.
4. Numbers come from code, never from the language model.
5. Platform metrics are never merged across platforms without noting definition differences.
6. Synthetic data is always labelled "Demo data" and is never used to claim model validity.

## 6. Scope: modules and acceptance criteria

All modules below are in v1.0. IDs are used in `task.md`.

| ID | Module | Key acceptance criteria |
|---|---|---|
| M1 | Authentication and account | Register, email verification, login/logout, password reset, profile, session list and revoke, account deletion (hard delete within 30 days), optional TOTP 2FA. A user can never read another user's data (tested). |
| M2 | Platform integration | YouTube via Google OAuth (Data API v3 + Analytics API); Instagram via Meta OAuth for professional accounts. State and PKCE validation, minimum scopes, encrypted refresh tokens, expiry and revocation handled, disconnect works, unavailable metrics are explained in the UI. Manual CSV upload as fallback. |
| M3 | Performance analytics | Daily, weekly and monthly views; period comparison; best and worst content; trends; per-platform definitions kept separate. Historical snapshots, never overwritten. |
| M4 | Weakness detection | Rule + statistics engine producing findings with: problem, evidence, possible cause, confidence, action, metric to monitor. Covers irregular uploads, low CTR, low retention, low engagement, declining views. |
| M5 | ML prediction | View-range prediction, engagement prediction, subscriber forecast, performance classification, anomaly detection, content clustering. Chronological splits, model cards, versioning, monitoring. Gated by minimum data. |
| M6 | GenAI recommendations | Titles, descriptions, tags, content ideas, thumbnail suggestions, posting-time suggestions, all grounded in the creator's own history. No keyword stuffing. |
| M7 | AI Creator Assistant | Tool-calling assistant over the creator's metrics, in English, Hindi, Marathi or Hinglish. Says "I don't have that data" when it does not. Every number is verified against tool results. |
| M8 | Thumbnail analysis | Resolution, brightness, contrast, clutter, text readability, face presence, colour distribution. Reports measurements and suggestions only; never claims to predict popularity. |
| M9 | Growth diagnosis | Signature view: what is happening, why it might be, evidence, what to improve, what to do next. |
| M10 | Learning path | 30-day personalised plan from detected weaknesses; goals; tasks; reminders; progress; plan updates. |
| M11 | Experiment lab | Log hypothesis, change, start date, before and after metrics, comparison against a control group of untouched content, with an uncertainty statement. Links to YouTube native tests where relevant. |
| M12 | Benchmarking | Compare against peer groups using public data only (and consented datasets). Peer-group method and limits explained. |
| M13 | Improvement tracking | Every recommendation has a status (new, accepted, done, measuring, result). Before/after metrics shown with causal caution. |
| M14 | Calendar and reports | Content calendar, weekly and monthly reports, PDF export with heatmaps and charts. |
| M15 | Settings and privacy | Connected platforms, permissions, 2FA, data export (JSON/CSV), disconnect, delete account, consent toggles (including shared model training, default off). |

## 7. Functional requirements (summary)

- FR-1: Each user sees only their own data; tenant isolation is enforced at API and database level.
- FR-2: Sync runs on connect, then on schedule, and on manual request within rate limits.
- FR-3: Every chart and metric has a plain-language explanation available on hover or tap.
- FR-4: Every finding and recommendation shows its evidence and confidence.
- FR-5: Every button performs a real action wired to the backend.
- FR-6: Empty, loading, error, expired-permission and quota-exceeded states exist for every data view.
- FR-7: Reports download as PDF.
- FR-8: Demo mode lets anyone explore the product with clearly labelled synthetic data, with no account connection.

## 8. Non-functional requirements

| Area | Requirement |
|---|---|
| Security | OWASP ASVS Level 2 as the target; see `architecture.md` section 9 |
| Privacy | Consent, export, deletion, retention policy; compliance review for India's DPDP Act and applicable platform policies before launch |
| Performance | Dashboard API p95 under 500 ms from cached data; heavy work runs in background jobs |
| Availability | Target 99.5% for v1.0; daily backups, tested restore |
| Accessibility | WCAG 2.1 AA for text contrast, focus, keyboard navigation, chart alternatives |
| Responsiveness | Works from 360 px phone width up |
| Observability | Structured logs without secrets, error monitoring, job metrics, AI cost metrics |
| Cost control | Per-user monthly AI quota, caching, cheaper model for routine tasks |

## 9. Success metrics

- Activation: percentage of signups who connect an account and view a first diagnosis within 10 minutes.
- Value: recommendations marked done, and share with a measured outcome.
- Retention: weekly active creators, weekly brief open rate.
- Quality: assistant answers with zero ungrounded numbers (evaluation set), model error versus baseline.
- Trust: zero cross-tenant data incidents.

## 10. Constraints and external dependencies

| Dependency | Constraint |
|---|---|
| Google OAuth verification | Sensitive analytics scopes require app verification before general users can connect. Start early. |
| YouTube API quotas | Daily quota applies. Sync must be incremental and cached. Verify current values in Google Cloud console. |
| Meta app review | Instagram insights require a professional account and approved permissions. Verify current permission names in Meta docs. Instagram ships behind a feature flag until approved. |
| LLM API | Paid per use. Quotas and caching required. |
| Data | Small beginner channels give little history. Models are gated by minimum data; pooled models only with user consent. |

## 11. Risks

| Risk | Mitigation |
|---|---|
| Scope too large | `task.md` dependency order and cut line; feature flags |
| External approvals delay launch | Start verification and review early; demo mode and CSV upload keep the product usable |
| Weak ML from tiny data | Statistical baselines first; honest "not enough data"; model cards |
| LLM hallucination | Facts layer, tool calling, number-grounding check, evaluation set |
| Competitors (YouTube Studio) copy features | Own the tracking-and-measuring loop and beginner learning path |
| Token or data breach | Encrypted tokens, RLS, audit logs, incident plan in `rollback.md` |

## 12. Open decisions

- Brand name: CreatorLens AI (this document) versus CreatorWise (shown in the UI mockup). Decide before building the landing page and domain.
- Pricing tiers and billing provider (free tier is required; paid tiers optional for v1.0).
- Final hosting provider (see `deployment.md`).

