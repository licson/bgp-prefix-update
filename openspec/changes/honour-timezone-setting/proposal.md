## Why

The `timezone` setting can be saved but is never read — timestamps in the dashboard are always UTC, and cron schedules run in the server's local timezone. The feature is specified but inactive. This change connects the setting to actual behavior: timestamps displayed in the configured timezone, and scheduled jobs firing in that same timezone.

## What Changes

- Backend exposes `timezone` in the `/auth/bootstrap` response so the frontend can use it globally
- Frontend reads `timezone` from bootstrap and formats all displayed timestamps using the configured timezone via native `Intl` APIs
- Backend APScheduler initializes with the configured timezone, so cron expressions are evaluated in that timezone
- The timezone setting defaults to `UTC` when not configured
- Changing the timezone requires a daemon restart for the scheduler to pick it up

## Capabilities

### New Capabilities
<!-- No new capabilities — modifying existing ones. -->

### Modified Capabilities
- `system-settings`: The existing "Configure timezone" scenario requires timestamps to display in the configured timezone — this change implements that behavior and adds timezone to the bootstrap response
- `scheduling`: Add requirement that cron schedules run in the configured timezone

## Impact

- `src/irr_daemon/config/__init__.py` — add `timezone` field to Pydantic `Settings`
- `src/irr_daemon/web/routes_auth.py` — add `timezone` to bootstrap response
- `src/irr_daemon/scheduler/manager.py` — pass timezone to `AsyncIOScheduler` and `CronTrigger`
- `web/src/store/config.ts` — add `timezone` to Zustand store
- `web/src/App.tsx` — hydrate timezone from bootstrap
- `web/src/lib/` — new `formatDate` utility
- ~9 frontend pages/components — replace inline date formatting with `formatDate`