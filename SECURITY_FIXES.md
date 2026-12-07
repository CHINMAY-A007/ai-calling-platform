# Security remediation — December 2026 report

Branch: `security/report-fixes-dec2026`. Scope: the 36 findings of the
security review (4 CRITICAL, plus HIGH/MED/LOW), applied in the report's fix
order. Tests: `tests/test_security_criticals_dec2026.py` and
`tests/test_security_next_dec2026.py` (40 tests, all passing).

## Required operator actions BEFORE deploying this branch

The fixed code fails closed. Set these environment variables first:

| Variable | Why |
|---|---|
| `JWT_SECRET_KEY` (32+ random bytes) | App aborts without it (A3). Compose previously set the dead name `JWT_SECRET`. |
| `AUTH_REQUIRED` | Now defaults to `true` (A2). Set `false` only for an isolated sandbox. |
| `ADMIN_API_KEY` | Admin credential routes return 503 without it (A1). |
| `VOBIZ_WEBHOOK_SECRET` | Recording callback returns 503 without it (T1). Add `?token=<secret>` to every callback URL in the Vobiz dashboard (recording-callback, incoming, hangup, stream-status). |
| `TELEPHONY_ENCRYPTION_KEY` or `AICALL_ENCRYPTION_KEY` | Secret encryption refuses to run without it (E1/E7). |
| `WHATSAPP_APP_SECRET` | Meta webhook returns 503 without it (T5). From the Meta app dashboard. |
| `WHATSAPP_PROXY_SECRET` | WhatsApp proxy endpoint returns 503 without it (T5). |
| `POSTGRES_PASSWORD`, `OPENWA_API_KEY`, `OPENWA_SESSION_ID` | Compose no longer carries defaults (T10). |

Also rotate, everywhere they were ever used: the committed OpenWA key
(`owa_k1_…` in old compose files), all Vobiz and Gemini keys, all DB
passwords, and any secret that was encrypted under the old repo-known
fallback key (re-enter them in the console so they are re-encrypted under the
new key).

## Status by finding

### Register E — encryption and keys
| ID | Severity | Status |
|---|---|---|
| E1 | CRITICAL | **Fixed in code.** Fallback key deleted; encrypt refuses to run without a configured key. Rotate stored secrets (above). |
| E2 | HIGH | Remaining: key is still SHA-256(passphrase); move to KMS/HKDF (envelope design, report p. "Target design"). |
| E3 | HIGH | Remaining: Fernet has no per-tenant AAD; needs the envelope scheme. Note: ciphertexts are NOT cross-key readable anymore by default — each deployment needs its own key. |
| E4 | MED | **Fixed in code.** Custom stream cipher can no longer encrypt; `cryptography` is now required for encryption. Legacy stream ciphertexts still decrypt for migration. |
| E5 | MED | Partial: unchanged plaintext passthrough for legacy rows; failure still returns "" with a logged error. Silent-swallow rework pending. |
| E6 | HIGH | Remaining: rotation job still unwired; needs key_id headers (envelope scheme). |
| E7 | CRITICAL | **Fixed in code.** Hard-coded passphrase deleted; legacy pgcrypto read requires AICALL_ENCRYPTION_KEY. |
| E8 | HIGH | Remaining: MCP connector keys still plaintext in DB. |
| E9 | CRITICAL | Remaining (largest item): recordings/transcripts still plaintext at rest; needs per-tenant encrypted storage + retention. |

### Register A — authentication and sessions
| ID | Severity | Status |
|---|---|---|
| A1 | CRITICAL | **Fixed in code + SQL.** Admin routes need ADMIN_API_KEY or an operator JWT; the JWT secret is no longer an admin key; upsert no longer moves users across tenants. |
| A2 | CRITICAL | **Fixed in code.** AUTH_REQUIRED defaults to true. |
| A3 | HIGH | **Fixed in code.** JWT_SECRET_KEY required (32+ bytes), startup aborts otherwise; file/time fallbacks removed. |
| A4 | HIGH | Partial: hand-rolled decoder deleted, PyJWT only. Remaining: 15-min tokens + rotating refresh + jti denylist. |
| A5 | HIGH | Remaining: server still accepts `?access_token=`/`?token=`; removing it needs console frontend changes (header/cookie auth) plus a one-time ticket for WebSocket/media URLs. |
| A6 | MED | Remaining: JWT in localStorage + unsafe-inline CSP (frontend rework). |
| A7 | MED | **Fixed in code.** Reset tokens no longer logged. |
| A8 | MED | Remaining: credentials.json plaintext path still supported. |
| A9 | LOW | Remaining: Argon2id migration plan. |
| A10 | MED | Remaining: rate limiter still keys on proxy IP behind Render. |

### Register T — transport, webhooks, secrets
| ID | Severity | Status |
|---|---|---|
| T1 | CRITICAL | **Fixed in code.** Callback authenticated (fail closed), Vobiz-host allowlist, no redirects with credentials, camp_id sanitized. |
| T2 | HIGH | **Fixed in code.** Same allowlist + no-redirect policy on the stored-URL stream/download paths. |
| T3 | CRITICAL | **Fixed in code.** /ws/vobiz requires a 120s HMAC token minted into the answer XML, bound to the call; unauthenticated connections are closed before accept. |
| T4 | HIGH | **Fixed in code.** /vobiz/incoming and /vobiz/hangup verify the shared secret (constant-time) when configured; the Vobiz account token is no longer accepted. Set VOBIZ_WEBHOOK_SECRET + dashboard URLs (above). |
| T5 | MED | **Fixed in code.** Meta webhook verifies X-Hub-Signature-256 (fail closed); proxy secret enforced with constant-time compare; GET verify token compare_digest. |
| T6 | MED | Remaining: MCP inbound secret `!=` compare; DNS-rebinding guard. |
| T7 | MED | Remaining: Gemini key still in URL query at call sites (Google Live API pattern); log scrubbing pending. |
| T8 | MED | Partial: HSTS added. Strict CSP remains (frontend rework). |
| T9 | HIGH | Partial: container now runs as non-root user. Remaining: trixie base, sslmode=verify-full. |
| T10 | HIGH | **Fixed in repo.** Committed secrets removed from compose files and the env example; DB port bound to localhost. **The leaked OpenWA key must still be rotated.** |

### Register I — tenant isolation
| ID | Severity | Status |
|---|---|---|
| I1 | HIGH | **Fixed in code + migration.** Every settings read/write is tenant-filtered; `scripts/migrate_settings_rls.sql` adds RLS + FORCE. Run the migration. |
| I2 | HIGH | **Fixed in code.** Pooled connections always (re)set the tenant and clear it on failure (fail closed). Per-transaction scoping remains as a deeper rework. |
| I3 | HIGH | Partially addressed: with AUTH_REQUIRED defaulting to true, unauthenticated tenant fallback only happens when open mode is explicitly chosen. Background jobs still use the default tenant. |
| I4 | HIGH | Remaining: runtime DB role must not own tables / have BYPASSRLS (deployment task). |
| I5 | HIGH | Remaining: recording list/stream endpoints still lack per-tenant checks. |
| I6 | MED | Remaining: app_settings global table (one Gemini key/SMTP for all tenants). |
| I7 | MED | Remaining: ~174 routes rely on the middleware wall instead of declaring auth. |

## Before this repo can go public

1. Rotate every key that ever appeared in the repo (OpenWA, Vobiz, Gemini,
   DB passwords, old fallback-encrypted secrets). Deleting them from the
   latest commit is not enough — git history keeps them.
2. Purge git history (git filter-repo or a fresh repo with clean history).
3. Finish at minimum E9 (plaintext recordings), I5 (recording endpoint
   tenant checks) and A5 (tokens in URLs) — these expose customer data.
4. Re-run a security review on the public candidate.

## Verification

```
python -m pytest tests/ -q
# 40 passed
```
