> **[TEMPLATE — NEEDS LEGAL REVIEW]**
> This document is a starter template drafted during engineering build. It must be reviewed by a qualified legal professional (including India DPDP Act compliance) before publishing or onboarding real users.

# Privacy Policy — CreatorLens AI

**Last Updated:** [DATE — FILL BEFORE LAUNCH]  
**Contact / Grievance Officer:** [PRIVACY EMAIL — FILL BEFORE LAUNCH]

## 1. Who We Are
CreatorLens AI ("we", "our", "us") provides creator analytics, weakness diagnosis, learning plans, and experiment tracking for content creators.

## 2. Information We Collect
- **Account data:** Email address, display name, hashed password (Argon2id), optional 2FA configuration, and session metadata (hashed IP and user agent).
- **Connected platform data (only via official OAuth with your explicit authorization):** Public channel profile, video/post metadata, and channel/content analytics snapshots from YouTube (via YouTube Data API v3 and YouTube Analytics API) or Instagram Professional accounts (when enabled). We **never** ask for or store your social media passwords.
- **Uploaded files:** CSV exports or thumbnail images you explicitly upload for analysis.
- **Preferences & activity:** Goals, learning tasks, experiments, recommendations, and AI Assistant chat history.
- **Consent records:** Explicit timestamps and versions for optional consents (such as shared model training, which is **off by default**).

## 3. How We Use Your Data
- Compute analytics, findings, heatmaps, and reports for your account only.
- Power the AI Creator Assistant using tool calls strictly scoped to your own data.
- Track outcomes of recommendations and experiments you choose to log.
- Send transactional emails (email verification, password reset, optional reminders).
- We do **not** sell your personal data or share your private analytics with other creators.

## 4. Token Security & Isolation
- OAuth access and refresh tokens are encrypted at rest and never exposed in browser storage, frontend bundles, or application logs.
- Every database record is isolated per user account with application-level checks and database Row-Level Security.

## 5. Data Retention
- **OAuth tokens:** Stored until you disconnect the platform or delete your account, at which point they are deleted and revoked at the provider where supported.
- **Synced analytics snapshots:** Retained while your account is active; deleted within 30 days of account deletion or upon disconnect if you choose "delete synced data".
- **Chat history & audit logs:** Retained up to 12 months (or deleted sooner on request).
- **Backups:** Rolling encrypted backups are retained for 14–30 days; deleted accounts age out of backups upon expiry.

## 6. Your Rights
You may at any time from **Settings → Security & Privacy**:
- Export your data in JSON/CSV format.
- Withdraw consent (including shared model training).
- Disconnect any connected platform.
- Permanently delete your account.

## 7. Platform Disclosures
Use of YouTube API Services is subject to Google's Privacy Policy and the YouTube Terms of Service. You may revoke CreatorLens AI's access at any time via Google Security Settings or inside CreatorLens AI Settings.
