# Known Gaps & Unverified External Details

This file tracks items that cannot be verified offline without live external credentials, Docker/PostgreSQL on the local Windows host, or legal review.

| ID | Area | Status | Reason / What to Verify |
|---|---|---|---|
| KG-1 | Docker Compose & Live PostgreSQL RLS | Not run locally | Docker and PostgreSQL/Redis are not installed on the build host. `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, Alembic migrations (including `pgvector` and RLS SQL), and `scripts/verify.sh` are authored and validated statically; run `docker compose up --build` and `make verify` in a Docker host to verify live container health and PostgreSQL RLS enforcement. |
| KG-2 | YouTube Data API v3 & Analytics API live calls | `# UNVERIFIED against live API` | Mocked and unit-tested against documentation-based fixtures. Requires real `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and an authorized test channel to confirm exact field shapes, retention `audienceWatchRatio` report rows, and quota consumption. |
| KG-3 | Instagram Graph API / Meta OAuth live calls | `# UNVERIFIED against live API` | Behind `FEATURE_INSTAGRAM=false`. Requires Meta App Review and an Instagram Professional account to confirm exact current Graph API version endpoints, metrics (`reach`, `impressions`, `saved`, `shares`), and permission scopes. |
| KG-4 | Live LLM providers (Anthropic / OpenAI / Gemini) | Offline `fake` mode only | Adapters built against official REST/SDK shapes; live responses, token usage, latency, and multilingual Hindi/Marathi/Hinglish quality require real `LLM_API_KEY` and human fluent-reader review. |
| KG-5 | Local multilingual embedding model (`intfloat/multilingual-e5-small`) | Stub mode (`EMBEDDING_PROVIDER=stub`) | Dev/CI uses deterministic hash-based embeddings so tests run fast and offline without downloading ~470MB weights. Production `EMBEDDING_PROVIDER=local` requires `sentence-transformers` model download and verification. |
| KG-6 | Legal review (Privacy Policy, Terms, DPDP Act) | Draft templates only | Templates in `docs/legal/` are clearly marked as templates needing qualified legal review before launch. |
| KG-7 | Backup/restore drill & live staging deploy (`K-4`, `L-2..L-7`) | Scripts/blueprints ready | `scripts/backup_restore.sh`, `scripts/load_test_locust.py`, `render.yaml`, and `.github/workflows/ci.yml` are written; live `pg_dump` restore verification and container Trivy scan require a Docker/PostgreSQL host, and staging/prod provisioning requires human hosting secrets (`HUMAN_TODO.md`). |
