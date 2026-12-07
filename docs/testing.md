# CreatorLens AI: Testing Strategy

## 1. Principles

- Test behaviour that matters: privacy, correctness of numbers, honest wording, failure handling.
- Every feature ships with tests; every bug fix starts with a failing test.
- External APIs are never called in normal tests; use recorded fixtures and mocks.
- Numbers in the UI must be traceable to tested code.

## 2. Test layers

| Layer | Tools | What it covers | When |
|---|---|---|---|
| Unit | pytest | Services, metric calculations, rules, confidence scoring, feature engineering | Every commit |
| API | pytest, httpx test client | Endpoints, validation, auth failures, error shape | Every commit |
| Integration | pytest with PostgreSQL and Redis containers | Repositories, RLS, migrations, Celery jobs | Every pull request |
| Integration APIs | respx or recorded fixtures | YouTube and Meta clients: success, expired token, revoked, quota, empty metrics | Every pull request |
| Security | pytest plus `pip-audit`, `npm audit`, secret scan | Checklist in `security.md` | Every pull request and before release |
| ML | pytest, evaluation scripts | Leakage checks, baseline comparison, data gates, reproducibility | Training runs and CI smoke |
| GenAI evaluation | Evaluation set run with the real or a stub model | Grounding, refusals, language, banned claims | Prompt or model change, weekly |
| Frontend unit | Vitest, Testing Library | Components, states, hooks | Every commit |
| End-to-end | Playwright | Critical user flows | Every pull request to main and before release |
| Accessibility | axe checks in Playwright, manual keyboard pass | Contrast, labels, focus | Before release |
| Load | k6 or Locust | Dashboard, sync, assistant under load | Before release |
| Restore drill | Manual script | Backup restore works | Before release, then monthly |

## 3. Must-have tests

**Tenant isolation**
```python
def test_user_cannot_read_other_users_channel(client, user_a, user_b, channel_of_b):
    r = client.get(f"/api/v1/analytics/overview?channel_id={channel_of_b.id}", auth=user_a)
    assert r.status_code in (403, 404)
```
Repeat for every resource type (content, findings, recommendations, conversations, reports, experiments, exports).

**Auth:** wrong password, locked-out account, expired and reused refresh tokens, unverified email, reset link reuse, 2FA required.

**Integrations:** token refresh success and failure, revoked permission marks the account expired, quota exceeded pauses sync, metrics missing produce "unavailable" with a reason, disconnect revokes and deletes tokens.

**Metrics and findings:** fixtures with known answers (for example a channel with irregular uploads must produce the irregular-upload finding with the expected evidence; a channel with steady uploads must not).

**Outcome tracking:** a recommendation accepted with a baseline, later data supplied, expected delta and caveat produced; no outcome before the window ends.

**Honesty rules:** no output string contains banned claims ("guaranteed", "go viral"); predictions below the data gate return `insufficient_data`; demo data always carries the demo flag.

**Migrations:** upgrade and downgrade on an empty database and on a copy of staging data; old application version runs against the new schema (expand/contract check).

**Privacy:** export contains everything the user owns and nothing else; account deletion removes rows and files and revokes tokens.

## 4. ML tests

- Split test: training rows are all earlier than validation rows, which are earlier than test rows.
- Leakage test: no feature uses data from after the prediction time.
- Baseline test: a model is activated only if it beats the rolling-median baseline on the held-out period.
- Reproducibility: fixed seeds give the same metrics.
- Gate test: too few videos returns `insufficient_data`.
- Calibration check for range models: roughly 80% of actual values fall inside the 10th to 90th percentile range.

## 5. Assistant evaluation set

Store 50 to 100 cases in `backend/tests/eval/assistant.jsonl`:

```json
{"id": "q001", "fixture": "channel_declining_views", "question": "Why are my views down this month?",
 "must_call_tools": ["compare_periods", "get_findings"],
 "must_mention_numbers_from": ["compare_periods"], "language": "en", "banned": ["guaranteed", "go viral"]}
```

Case groups: normal questions, unavailable data ("what is my revenue?" when not accessible), vague questions, cross-user attempts, prompt-injection in comments, Hindi, Marathi and Hinglish questions, requests for guarantees. Metrics: grounded-number rate (target 100%), correct refusal rate, tool-use correctness, language match. Thresholds are set after the first baseline run and then only tightened.

## 6. CI gates

A pull request cannot merge unless these pass: lint, types, unit, API, integration, migration test, security checks, frontend tests, build. `main` additionally runs the end-to-end suite. Coverage target: start at 70% for services and rules and raise it; coverage never replaces the must-have tests above.

## 7. Test data

- Factories for users, channels, content and snapshots.
- A set of named fixture channels (steady, irregular, declining, spiky, very small) used by metrics, diagnosis and evaluation tests.
- Synthetic data is always flagged and never mixed into real-data evaluation.

## 8. Manual exploratory checklist (before release)

Try the product as a beginner: confusing words, empty states, slow connections, a revoked Google permission, a channel with almost no videos, a non-English channel, a very large channel, mobile browser, screen reader, and an angry-looking error. Fix anything a beginner would not understand.

