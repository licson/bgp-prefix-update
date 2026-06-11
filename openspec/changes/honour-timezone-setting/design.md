## Context

The `timezone` setting is persisted in the `system_settings` table and exposed via `GET /api/settings`, but no code reads it. All timestamps in API responses are naive UTC datetimes. The frontend renders dates with `new Date(value).toLocaleString()` which defaults to the browser's locale. The APScheduler runs without a timezone argument, using the server's local time.

## Goals / Non-Goals

**Goals:**
- Frontend displays all timestamps in the configured timezone using native `Intl` APIs
- Backend bootstrap returns the configured timezone to the frontend
- APScheduler evaluates cron expressions in the configured timezone
- Default to UTC when no timezone is set
- No new external dependencies

**Non-Goals:**
- Converting timestamps in the backend API layer (API continues to return UTC ISO strings)
- Live scheduler reload on timezone change (requires daemon restart)
- Database column migration to `timestamptz`
- Per-user timezone support (single global setting)

## Decisions

1. **Frontend-side formatting via bootstrap** — Timezone value is delivered to the frontend through the existing `/auth/bootstrap` response (added alongside `display_name` and `ui_theme`). A shared `formatDate()` utility reads it from the Zustand config store and calls `toLocaleString(undefined, { timeZone })`.

2. **API returns UTC, frontend formats** — The backend continues returning naive UTC ISO strings. The frontend applies the configured timezone during display. This keeps the API contract stable and allows a future per-user timezone feature without API changes.

3. **Native Intl, no date library** — The existing inline `toLocaleString()` calls are replaced with the shared utility. No `date-fns`, `dayjs`, or `moment` needed.

4. **zoneinfo from stdlib** — Backend uses Python 3.12's built-in `zoneinfo.ZoneInfo` to construct timezone objects for APScheduler. No `pytz` dependency.

5. **Restart-required for scheduler** — Changing the timezone requires a daemon restart for the scheduler to pick it up. Documented behavior. The frontend formatting updates immediately on next page load since bootstrap is re-fetched.

## Risks / Trade-offs

- [Browser Intl differences] → `Intl.DateTimeFormat` is well-supported in all modern browsers; no issue for this project's audience
- [Restart-required scheduler change] → Admins changing timezone must restart daemon; acceptable trade-off for implementation simplicity
- [Timezone not set = empty string] → Backend defaults to `UTC` in the Pydantic `Settings` class, so `resolve_setting` always returns a valid value