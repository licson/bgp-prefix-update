## 1. Database: System Settings Table

- [ ] 1.1 Add `system_settings` SQLAlchemy model to `db/tables.py` (key text PK, value text, updated_at timestamptz)
- [ ] 1.2 Generate and run Alembic migration for the new table
- [ ] 1.3 Add `system_settings` table creation to the database initialization SQL

## 2. Backend: Settings API

- [ ] 2.1 Create `routes_settings.py` with `GET /api/settings` endpoint returning all settings with source metadata
- [ ] 2.2 Create `PUT /api/settings` endpoint accepting key-value pairs and persisting to DB
- [ ] 2.3 Add admin-only access control to both endpoints
- [ ] 2.4 Add audit logging for setting changes
- [ ] 2.5 Implement settings loader that merges DB values with env vars (env vars win)
- [ ] 2.6 Register routes in `main.py` lifespan

## 3. Backend: Runtime Settings Integration

- [ ] 3.1 Use `display_name` setting in page title rendering or response headers
- [ ] 3.2 Use `routinator_url` setting in RPKI validation client (fall back to env var default)
- [ ] 3.3 Implement audit log retention cleanup background task
- [ ] 3.4 Register retention cleanup as a scheduled job (daily) if `audit_log_retention_days > 0`

## 4. Frontend: System Settings Page

- [ ] 4.1 Create `SystemSettings.tsx` page component with a form for all settings
- [ ] 4.2 Implement input fields: text for display name, number for retention, timezone selector, SMTP fields (text for host/port/user, password field), text for Routinator URL
- [ ] 4.3 Wire form to GET/PUT /api/settings with TanStack Query
- [ ] 4.4 Add route for `/settings` in App.tsx (admin only)
- [ ] 4.5 Add "Settings" nav item in Layout.tsx (visible to admin only, with gear icon)

## 5. Verification

- [ ] 5.1 Verify settings are persisted and returned correctly
- [ ] 5.2 Verify display name changes reflect in the UI
- [ ] 5.3 Verify non-admin users cannot access settings page or API
- [ ] 5.4 Verify env vars take precedence over DB settings
- [ ] 5.5 Verify audit log retention cleanup deletes old entries