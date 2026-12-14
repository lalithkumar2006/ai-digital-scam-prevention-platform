# Security Architecture & Access Control

## 1. Authentication & Token Lifecycle
- **Password Hashing**: `bcrypt` via `passlib` (`CryptContext`). Plaintext passwords are never stored, logged, or exported to Excel.
- **JWT Access Tokens**: Short-lived (`30 minutes` default) signed HS256 JWTs containing `sub`, `roles`, `type="access"`, and unique `jti`.
- **Refresh Token Rotation**: Refresh tokens (`7 days` default) carry unique `jti` claims; every `/api/v1/auth/refresh` call revokes the previous `jti` in Redis (or memory fallback) before issuing a new token pair.

## 2. Role-Based Access Control (RBAC)
- **`user`**: Submit scans across all 8 categories, inspect personal scan history, submit threat reports, manage personal notifications and profile.
- **`analyst`**: All `user` permissions + verify Threat Intelligence IOCs, review community Threat Reports, view ML benchmarks and system health.
- **`admin`**: Full governance over `/api/v1/admin/*` and `/api/v1/excel/*` (user status/roles, settings, audit logs, API logs, workbook rebuilds, and conflict resolution).

## 3. Input Masking & Fail-Closed Threat Intelligence
- `ml_models.features.mask_sensitive_text()` redacts OTP codes, 12–19 digit card/account numbers, and inline API keys before persisting `scans.masked_input` or syncing to Excel.
- Unavailable, unconfigured, timed-out, or rate-limited external Threat Intelligence providers return `UNAVAILABLE` / `RATE_LIMITED` / `ERROR` and are **never** treated as `CLEAN`.
- Scans classified as `Safe` explicitly display a caution disclaimer stating that absence of detection never guarantees complete safety.

## 4. Secret Hygiene & Edge Protection
- All credentials (`SECRET_KEY`, `DATABASE_URL`, Threat Intel API keys, `MICROSOFT_CLIENT_SECRET`, Cloudflare tokens) reside exclusively in `.env` / platform secret managers and are excluded via `.gitignore`.
- Microsoft Graph integration uses OAuth 2.0 Authorization Code flow (`MSAL`) — never asking for or storing Microsoft account passwords.
- Cloudflare DNS/WAF terminates HTTPS in production while CORS restricts browser origins to configured production domains.
