## Why

System-wide configuration (display name, audit log retention, timezone, SMTP server, Routinator URL) currently requires environment variable changes and container rebuilds. A system settings page with persistent storage in the database allows admins to configure these values at runtime without redeployment, and provides a foundation for future configuration options.

## What Changes

- **New `system_settings` database table** — key-value store for runtime configuration
- **System settings API** — `GET/PUT /api/settings` for reading and updating settings
- **System settings page** — new `/settings` route with a form UI for admins
- **Configurable settings**:
  - System display name (used in page title, notifications)
  - Audit log retention days (auto-prune entries older than N days)
  - Timezone (for log timestamps, schedule display)
  - SMTP server host/port/user/pass (currently unused — stored for future notification delivery)
  - Routinator URL (override the `ROUTINATOR_URL` env var at runtime)
- **Audit log retention job** — optional periodic task that deletes entries older than the configured retention period

## Capabilities

### New Capabilities
- `system-settings`: Runtime system configuration with persistent storage and admin UI

### Modified Capabilities
- `web-dashboard`: Add System Settings page to the navigation and RBAC requirements
- `scheduling`: Add audit log retention cleanup as an optional scheduled job

## Impact

- **Database**: New `system_settings` table (key text PK, value text, updated_at timestamptz)
- **Backend**: New `routes_settings.py` module; settings loaded at startup with DB override; audit log retention cleanup job
- **Frontend**: New `SystemSettings.tsx` page, add route in `App.tsx`, add nav item in `Layout.tsx` (admin only)
- **Dependencies**: `@mui/x-date-pickers` for timezone selector if needed