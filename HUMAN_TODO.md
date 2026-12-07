# Human Action Required (HUMAN_TODO.md)

The application runs completely offline in mock mode (`INTEGRATIONS_MODE=mock`, `LLM_PROVIDER=fake`, `EMBEDDING_PROVIDER=stub`) without any external credentials. Complete the items below when you are ready to enable live integrations, real AI models, and production deployment.

---

## 1. Brand, Domain & Legal Review (Tasks A-7, A-10, L-5)
1. Confirm final brand name (`CreatorLens AI` is configured via `PRODUCT_NAME` in `backend/app/core/constants.py` and `PRODUCT_NAME` in `frontend/src/lib/constants.js`).
2. Register your production domain (e.g. `creatorlens.ai` or `app.yourdomain.com`) and configure DNS records.
3. Have a qualified legal professional review the template drafts in:
   - `docs/legal/privacy-policy.md`
   - `docs/legal/terms-of-service.md`
4. Complete an India DPDP Act compliance review (data retention periods, grievance officer contact, consent wording).
5. Publish the reviewed Privacy Policy and Terms of Service at public URLs and link them on the OAuth consent screens and in the app footer.

---

## 2. Google Cloud Project, YouTube APIs & OAuth Verification (Tasks A-8, A-9, D-2, B-10)
1. Go to [Google Cloud Console](https://console.cloud.google.com/) and create a new project (e.g., `CreatorLens AI`).
2. Enable the following APIs in **APIs & Services → Library**:
   - **YouTube Data API v3**
   - **YouTube Analytics API**
3. Configure **APIs & Services → OAuth consent screen** (External):
   - Add app name, support email, developer contact email, and links to your live Privacy Policy and Terms of Service.
   - Add only the minimum required scopes:
     - `https://www.googleapis.com/auth/youtube.readonly`
     - `https://www.googleapis.com/auth/yt-analytics.readonly`
     - (Optional, only if enabling Google Sign-In `B-10`): `openid`, `email`, `profile`
   - Add test users while the app is in Testing mode.
4. Create an **OAuth 2.0 Client ID** (Web application):
   - Authorized redirect URI (local): `http://localhost:8000/api/v1/integrations/youtube/callback`
   - Authorized redirect URI (production): `https://api.yourdomain.com/api/v1/integrations/youtube/callback`
   - If enabling Google Sign-In (`B-10`), add `http://localhost:8000/api/v1/auth/google/callback` and its production equivalent.
5. Submit the app for **Google OAuth App Verification** (required for sensitive YouTube Analytics scopes before general users can connect).
6. Set environment variables:
   - `GOOGLE_CLIENT_ID=<your-client-id>`
   - `GOOGLE_CLIENT_SECRET=<your-client-secret>`
   - `GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/integrations/youtube/callback`
   - `YOUTUBE_SCOPES=https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly`
   - `INTEGRATIONS_MODE=live` (when ready to switch from `mock`)
   - `FEATURE_GOOGLE_SIGNIN=true` (optional, once configured)

---

## 3. Meta Developer App & Instagram Permissions (Tasks A-9, D-9, D-10)
1. Go to [Meta for Developers](https://developers.facebook.com/) and create an App.
2. Add the **Instagram** / **Facebook Login for Business** product as required by Meta's current Instagram Graph API flow.
3. Verify current permission names in Meta's official documentation (implemented against docs, marked `# UNVERIFIED against live API` until tested):
   - `instagram_basic`
   - `instagram_manage_insights`
   - `pages_show_list` (if linking via Facebook Page)
4. Configure the exact OAuth redirect URI:
   - Local: `http://localhost:8000/api/v1/integrations/instagram/callback`
   - Production: `https://api.yourdomain.com/api/v1/integrations/instagram/callback`
5. Submit for **Meta App Review** with screencasts explaining each permission.
6. Set environment variables:
   - `META_APP_ID=<your-app-id>`
   - `META_APP_SECRET=<your-app-secret>`
   - `META_REDIRECT_URI=http://localhost:8000/api/v1/integrations/instagram/callback`
   - `FEATURE_INSTAGRAM=true` (keep `false` until Meta App Review is approved)

---

## 4. LLM Provider API Key & Model Selection
1. Create an API key with your chosen LLM provider (Anthropic, OpenAI, or Google Gemini).
2. Set environment variables (never hardcode model names):
   - `LLM_PROVIDER=anthropic` (or `openai` or `gemini`; default is `fake`)
   - `LLM_API_KEY=<your-api-key>`
   - `LLM_MODEL_DEFAULT=<current-flagship-or-balanced-model-name>`
   - `LLM_MODEL_FAST=<current-fast-low-cost-model-name>`
3. For production multilingual embeddings (`Hindi`, `Marathi`, `Hinglish`), set:
   - `EMBEDDING_PROVIDER=local`
   - `EMBEDDING_MODEL=intfloat/multilingual-e5-small`

---

## 5. Hosting, Production Secrets, Object Storage & Email DNS (Tasks L-3, L-4)
1. Choose a hosting provider (a `render.yaml` blueprint is provided for Render; `docker-compose.yml` and Dockerfiles support any Docker host).
2. Provision PostgreSQL 16 (with `pgvector` extension enabled), Redis 7, and an S3-compatible private bucket.
3. Generate and set strong production secrets (never reuse dev values):
   - `SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(64))"`)
   - `TOKEN_ENCRYPTION_KEYS` (`k1:<fernet-key>` via `Fernet.generate_key()`)
   - `DATABASE_URL`, `REDIS_URL`
   - `OBJECT_STORAGE_BUCKET`, `OBJECT_STORAGE_ENDPOINT`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, `STORAGE_BACKEND=s3`
   - `APP_ENV=production`, `APP_BASE_URL`, `FRONTEND_URL`, `CORS_ORIGINS`, `COOKIE_DOMAIN`
   - `SENTRY_DSN`
4. Configure transactional email (SMTP) and set **SPF**, **DKIM**, and **DMARC** DNS records for your sending domain:
   - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM`

---

## 6. Live Verification & Creator Launch (Tasks L-5, L-6, L-7)
1. Run `docker compose up --build` and `make verify` in a Docker-enabled environment to verify all containers, PostgreSQL RLS, and Celery worker/beat end-to-end.
2. Run the live-connection checks listed in `docs/KNOWN_GAPS.md` using a real YouTube test channel and an Instagram professional test account.
3. Review `docs/release-checklist.md` sections 1–5 and sign off Go/No-Go.
4. Launch to a small cohort of real creators, monitor `/health`, error rates, YouTube API quota, and AI spend for the first 48 hours (`docs/release-checklist.md` section 7).
