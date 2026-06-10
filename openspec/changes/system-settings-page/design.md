## Context

The system currently has configuration only via environment variables (Pydantic Settings). The `schedule_config` table is the only runtime-configurable state. No system settings API or UI exists. The Routinator URL, JWT secret, and other settings require container rebuilds to change.

## Goals / Non-Goals

**Goals:**
- Create a `system_settings` key-value table for runtime configuration
- Create `GET/PUT /api/settings` admin-only endpoints
- Create a System Settings page at `/settings` with a form UI
- Support settings: system display name, audit log retention days, timezone, SMTP config (host/port/user/pass), Routinator URL
- Load settings at startup and merge with env vars (env vars take precedence)

**Non-Goals:**
- No SMTP notification delivery (storage only, for future use)
- No secrets encryption in the settings table
- No per-user settings
- No settings audit trail beyond what the audit log provides for the PUT operation

## Decisions

1. **Key-value table over typed columns** — A `system_settings(key text PK, value text, updated_at timestamptz)` table is simple, extensible, and requires no migration for new settings.
2. **Settings merge: env vars win** — At startup, load DB settings, then overlay env vars. This allows operators to pin critical values (e.g., Routinator URL) via env while letting others be runtime-configurable.
3. **Frontend: form with field types** — Each setting has a defined type (text, number, password) in the frontend form. SMTP password uses `type="password"` with a "set new password" pattern.
4. **Audit log retention cleanup as optional job** — A new `_cleanup_audit_logs_bg` background task runs on a schedule (configurable or when settings change), deleting entries older than the configured retention days.

## Risks / Trade-offs

- **[Security: SMTP password in DB]** Storing SMTP password in plaintext in the `system_settings` table is a risk. *Mitigation: The settings table is only accessible to admins. Future enhancement could use the vault encryption system.*
- **[Env var precedence confusion]** If a setting is both in DB and env var, the env var value is used but the UI shows the DB value. *Mitigation: The GET /api/settings response includes a `source` field indicating whether the value came from DB or env.*