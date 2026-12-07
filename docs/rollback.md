# CreatorLens AI: Rollback and Incident Plan

Goal: restore a safe, working service quickly, protect user data first, and learn from every incident. Prefer the smallest rollback that fixes the problem.

## 1. When to roll back

| Trigger | Action level |
|---|---|
| Error rate clearly above normal for 10+ minutes after deploy | Level 2 |
| Login, sync or dashboard broken for many users | Level 2 |
| Wrong or misleading analytics shown | Level 1 or 2, then fix |
| Assistant gives ungrounded numbers or unsafe claims | Level 1 (disable assistant) |
| Instagram or one feature failing | Level 1 (feature flag) |
| Migration caused errors or data problems | Level 3 |
| Suspected cross-user data exposure or token leak | Level 5 immediately |
| LLM provider outage or runaway cost | Level 1 (degrade AI) |
| YouTube or Meta API quota exhausted or access revoked | Level 1 (pause sync) |

The release owner decides. If unreachable, any maintainer may roll back; deciding to roll back is never blamed.

## 2. Rollback levels

### Level 1: Feature flag or degrade gracefully (seconds to minutes)
- Turn off the feature flag (for example `FEATURE_INSTAGRAM`, assistant, benchmarking, predictions).
- AI outage: the product continues with analytics and rule-based findings; assistant and generators show "temporarily unavailable". Lower quotas if cost is spiking.
- Quota or platform problems: pause scheduled sync, keep showing the last synced data with its timestamp.

### Level 2: Redeploy the previous application version (minutes)
1. Identify the last good image tag (recorded in `release-checklist.md` and `memory.md`).
2. Redeploy that tag for `api`, `worker` and `beat`. Redeploy the matching frontend build.
3. Confirm health checks, then run the smoke test.
4. Pause new signups if the problem affected data integrity.

Works safely because migrations follow expand/contract: the old code must still run on the new schema.

### Level 3: Database migration problems
Rules that make rollback possible:
- **Expand first:** add new columns or tables as nullable or with defaults; deploy code that uses them; backfill; only later remove old columns in a separate release (**contract**).
- Every migration has a tested `downgrade`, except destructive steps, which are never combined with a feature release.
- Never drop or rename a column in the same release that stops using it.

Steps:
1. Stop workers and beat so nothing writes during the fix.
2. If the migration is reversible and no data would be lost: `alembic downgrade -1`, then redeploy the previous version.
3. If not reversible or data is damaged: restore (Level 4).

### Level 4: Restore from backup (last resort for data loss)
1. Put the app into maintenance mode.
2. Restore the latest good backup or point-in-time into a **new** database; compare with the damaged one.
3. Replay or accept loss of changes since the backup; notify affected users if anything was lost.
4. Point the app to the restored database, run the smoke test, reopen.

Restore drills must be done before launch and monthly.

### Level 5: Security incident (suspected leak or breach)
1. **Contain:** disable affected feature or take the app into maintenance mode; block suspicious access.
2. **Rotate:** `SECRET_KEY`, database passwords, encryption keys (use the rotation process in `environment.md`), OAuth client secrets, LLM and email keys.
3. **Revoke:** revoke stored OAuth tokens at Google and Meta; invalidate all sessions and force re-login.
4. **Preserve evidence:** keep logs and audit trails; do not delete anything.
5. **Assess:** what data, which users, what time window.
6. **Notify:** inform affected users and any required authority within the legally required period (check DPDP Act and other applicable rules; get advice).
7. **Fix and verify** before reopening. Write a post-incident review.

## 3. Component-specific notes

| Component | Failure | Response |
|---|---|---|
| Celery beat | Duplicate schedules | Ensure a single beat instance; clear duplicates |
| Sync jobs | Stuck or looping | Pause the queue, inspect, make jobs idempotent, resume gradually |
| Token refresh | Many accounts flip to `expired` | Check client secret and Google status; do not delete tokens; prompt reconnect only if truly revoked |
| ML models | Bad model activated | Set the previous model version active in the registry (no redeploy needed) |
| Prompts | Quality regression | Revert the prompt file version and rerun the evaluation set |
| Frontend | Broken build | Redeploy the previous static build |
| Reports | Wrong PDF content | Disable report generation; regenerate after fix |

## 4. Communication

- Internal: post a short status in the project channel every 30 minutes during an incident.
- Users, for visible problems:

> **Subject: CreatorLens service update**
> We are experiencing an issue with [feature/service] that started at [time]. [What users may notice.] Your data and connected accounts are [safe / being checked]. We are working on a fix and will update you by [time].

- Security incidents need reviewed wording; do not speculate.

## 5. Roll-forward versus roll-back

Roll forward (hotfix) only when the fix is small, tested, and faster than a rollback. Otherwise roll back first, investigate calmly, then release again with the usual checks.

## 6. Post-incident review (within 5 days)

Use this template and save it in `docs/incidents/`.

```
Incident: ______  Date: ______  Severity: ______
Summary:
Impact (users, data, duration):
Timeline:
Root cause:
What went well:
What went wrong:
Action items (owner, due date, task ID):
Rules or checklist items to add:
```

Update `rules.md`, `release-checklist.md` and `memory.md` with anything learned.

