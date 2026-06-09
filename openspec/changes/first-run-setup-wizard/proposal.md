## Why

A freshly deployed instance has no users in the database. The login page is the only UI, but there is no way to create the first admin account through it — creating users requires an existing admin token (catch-22). The README documents a curl command that assumes you already have a token, which is impossible on first boot. Operators must manually INSERT into the database or temporarily disable auth, neither of which is an acceptable first-time setup experience.

## What Changes

- Add `GET /api/auth/bootstrap` endpoint that returns `{ needsSetup: true }` when no users exist, `{ needsSetup: false }` otherwise. No authentication required.
- Add `POST /api/auth/setup` endpoint that creates the first admin user (username + password). No authentication required. Only succeeds when `COUNT(users) = 0`. Returns `409 Conflict` if any user already exists. First concurrent request wins; subsequent requests get `409`.
- Add a `SetupWizard` page in the React SPA that is rendered instead of `Login` when `needsSetup` is `true`. The wizard collects username, password, and password confirmation. On success, the user is redirected to the login page to authenticate manually.
- Add a bootstrap status check in `App.tsx` that fetches `/api/auth/bootstrap` on mount and routes to either `SetupWizard` or `Login` accordingly.
- Add a safeguard in the auth API to prevent deletion of the last admin user.

## Capabilities

### New Capabilities
- `first-run-setup`: Bootstrap endpoint and setup wizard for creating the first administrator account when the application has no users.

### Modified Capabilities

## Impact

- Backend: `routes_auth.py` (new endpoints), `main.py` (lifespan unchanged, routes already registered dynamically)
- Frontend: `App.tsx` (bootstrap check + routing), new `SetupWizard` page component, `auth.ts` store (possible state extension)
- API surface: Two new unauthenticated endpoints (`GET /api/auth/bootstrap`, `POST /api/auth/setup`)
- Database: No schema changes; setup inserts into existing `users` table
- Existing auth flow unchanged for all cases where users already exist
