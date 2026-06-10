## Context

The `users` table has columns: `id, username, password_hash, role, created_at, updated_at`. The user creation dialog only captures username, password, and role. The user list table shows username and role columns. No self-service profile editing exists.

## Goals / Non-Goals

**Goals:**
- Add `full_name` and `email` columns to the `users` table
- Extend user creation/update API to accept and return these fields
- Add Full Name and Email columns to the user management table
- Add Full Name and Email fields to the add/edit user dialog
- Allow users to view/edit their own full name and email in a profile section

**Non-Goals:**
- No email verification or validation beyond basic format check
- No notification delivery (future change)
- No password reset flow (exists separately)

## Decisions

1. **Optional columns** — Both `full_name` and `email` are nullable and optional. Existing users get NULL for both.
2. **Extend existing endpoints** — `POST /api/users` and `PUT /api/users/{id}` accept optional `full_name` and `email`. `GET /api/users` and `GET /api/auth/me` return them.
3. **PUT endpoint for user update** — Either extend the existing `PUT /api/users/{id}/password` to a general `PUT /api/users/{id}` or add a new endpoint. A general update endpoint is cleaner.
4. **Self-service via GET/PUT /api/auth/me** — Allow users to update their own profile (full_name, email only, not role) via `PUT /api/auth/me`.

## Risks / Trade-offs

- **[Email used in future notifications]** Storing email now sets the foundation but SMTP delivery is not implemented. *Mitigation: Field exists but is purely informational until SMTP is configured in system settings.*