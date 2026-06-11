## 1. Database: System Settings Table

- [x] 1.1 Add `system_settings` SQLAlchemy model to `db/tables.py` (key text PK, value text, updated_at timestamptz)
- [x] 1.2 Generate and run Alembic migration for the new table

## 2. Backend: Settings API

- [x] 2.1 Create `routes_settings.py` with `GET /api/settings` endpoint returning all settings with source metadata
- [x] 2.2 Create `PUT /api/settings` endpoint accepting key-value pairs and persisting to DB
- [x] 2.3 Add admin-only access control to both endpoints
- [x] 2.4 Add audit logging for setting changes
- [x] 2.5 Implement settings loader that merges DB values with env vars (env vars win)
- [x] 2.6 Register routes in `main.py` lifespan

## 3. Backend: Runtime Settings Integration

- [x] 3.1 Use `display_name` setting in page title rendering or response headers
- [x] 3.2 Use `routinator_url` setting in RPKI validation client (fall back to env var default)
- [x] 3.3 Implement audit log retention cleanup background task
- [x] 3.4 Register retention cleanup as a scheduled job (daily) if `audit_log_retention_days > 0`

## 4. Frontend: System Settings Page

- [x] 4.1 Create `SystemSettings.tsx` page component with a form for all settings
- [x] 4.2 Implement input fields: text for display name, number for retention, timezone selector, SMTP fields (text for host/port/user, password field), text for Routinator URL
- [x] 4.3 Wire form to GET/PUT /api/settings with TanStack Query
- [x] 4.4 Add route for `/settings` in App.tsx (admin only)
- [x] 4.5 Add "Settings" nav item in Layout.tsx (visible to admin only, with gear icon)

## 5. Verification

- [x] 5.1 TypeScript type check passes (`tsc --noEmit`)
- [x] 5.2 Python syntax check passes (`py_compile`)
- [ ] 5.3 Verify settings are persisted and returned correctly (manual)
- [ ] 5.4 Verify display name changes reflect in the UI (manual)
- [ ] 5.5 Verify non-admin users cannot access settings page or API (manual)
- [ ] 5.6 Verify env vars take precedence over DB settings (manual)
- [ ] 5.7 Verify audit log retention cleanup deletes old entries (manual)