## Why

User records currently only store a username and role. Adding full name and email fields enables future email notification delivery (e.g., fetch failure alerts, push status reports) and helps identify users in audit logs and the user management page.

## What Changes

- **Add `full_name` and `email` columns** to the `users` table
- **Update user API** — `POST /api/users` accepts optional `full_name` and `email`; `GET /api/users` and `GET /api/auth/me` return them; `PUT /api/users/{id}` (new or extended) allows updating them
- **Update user management UI** — add Full Name and Email columns to the user table, add fields to the Add/Edit user dialog
- **Add user profile page or section** — allow users to view/edit their own full name and email

## Capabilities

### New Capabilities
- (none — this extends the existing user management feature in `web-dashboard`)

### Modified Capabilities
- `web-dashboard`: Update Multi-User Authentication requirement to include full_name and email in the user record

## Impact

- **Database**: Alembic migration to add `full_name text` and `email text` columns to `users` table
- **Backend**: `routes_auth.py` — extend user creation/update endpoints; `GET /api/auth/me` returns new fields
- **Frontend**: `Users.tsx` — update table columns and dialog form; add self-service profile editing to the AppBar user menu
- **Migration**: Existing users get NULL for both fields (optional)