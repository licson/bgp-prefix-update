## Context

The application currently has no mechanism for creating the first user account. The `users` table starts empty after migrations, and the login page is the only UI surface. Creating a user requires an admin JWT token, which requires a user, creating a catch-22. Operators must manually INSERT into PostgreSQL or temporarily disable auth.

The frontend (`App.tsx`) does a simple binary check: `if (!token) return <Login />`. There is no concept of "bootstrap state" or "first run" anywhere in the codebase.

This is an internal-facing tool deployed via Docker Compose on trusted networks, so timing-based attacks on the setup endpoint are an acceptable risk.

## Goals / Non-Goals

**Goals:**
- Provide a self-service mechanism for creating the first admin account via the web UI
- Make the first-time setup experience seamless: open browser, create admin, log in
- Ensure the setup endpoint is permanently disabled after the first user is created
- Prevent accidental lockout by disallowing deletion of the last admin account

**Non-Goals:**
- Multi-step onboarding wizard (e.g., configure first ASN, first router) — this change is scoped to account creation only
- Environment-variable-based initial admin seeding — can be added later but is out of scope
- Auto-login after setup — user must manually log in after creating their account
- Handling the "all admins deleted" recovery scenario via setup wizard — a safeguard in the auth API prevents the last admin from being deleted, making this impossible through normal API operations

## Decisions

### 1. Bootstrap check endpoint: `GET /api/auth/bootstrap`

**Decision:** Unauthenticated endpoint that returns `{ needsSetup: boolean }`.

**Rationale:** The frontend needs to know whether to show the setup wizard or the login form *before* any user is authenticated. The query is a simple `SELECT COUNT(*) FROM users` — no sensitive data is exposed.

**Alternative considered:** Could return `{ userCount: number }` and let the frontend decide. Rejected because exposing the user count is unnecessary; the boolean is sufficient and less informative to attackers.

### 2. Setup endpoint: `POST /api/auth/setup`

**Decision:** Unauthenticated endpoint that creates a user with `role: admin`. Only succeeds when `COUNT(users) = 0`.

**Rationale:** The first user must be an admin — there's no one else to delegate admin creation to. Allowing the caller to choose the role introduces a footgun (creating a viewer as the first user, who then can't create admins).

**Race condition handling:** Two concurrent requests will both see `COUNT(users) = 0`. The first `INSERT` succeeds; the second hits the unique constraint on `username` (or gets a `409` from the application-level check). This is acceptable for internal use. We use `SELECT COUNT(*) ... FOR UPDATE` inside a transaction to serialize, but even without it, the worst case is a duplicate-key error that maps to a user-friendly message.

**Alternative considered:** `pg_try_advisory_lock` to serialize setup requests. Rejected as over-engineering for an internal tool.

### 3. No auto-login after setup

**Decision:** The `POST /api/auth/setup` response returns the created user object but does NOT include a JWT token. The user is redirected to the login page to authenticate manually.

**Rationale:** This follows general security practice — credential creation and credential verification are separate concerns. It also ensures the login flow is exercised immediately, validating that the account works.

### 4. SetupWizard replaces Login when `needsSetup: true`

**Decision:** `App.tsx` fetches bootstrap status on mount and conditionally renders `<SetupWizard />` or `<Login />`.

**Rationale:** Minimal change to the existing routing logic. The SetupWizard is a separate page component with its own state, not a mode of the Login page.

### 5. Last-admin deletion safeguard

**Decision:** Add a check in `DELETE /api/auth/users/{user_id}` that prevents removing a user if they are the last remaining admin.

**Rationale:** If the last admin is deleted, there's no way to create new users or manage the system. This safeguard makes the scenario impossible through normal API operations. Recovery from a state where all admins are deleted requires direct database intervention, which is out of scope for this change.

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| Unauthenticated `POST /api/auth/setup` could be abused if app is exposed publicly before setup completes | Acceptable for internal-facing tooling. Document that the port should not be exposed to untrusted networks before setup is complete. |
| Race condition: two users hit setup simultaneously | First INSERT wins; second gets `409 Conflict` with a clear message. Acceptable for internal use. |
| Bootstrap endpoint reveals whether the system has been set up | Only a boolean is exposed — no user count, no usernames. Minimal information leakage. |
| SetupWizard could confuse users who expect a login form | The wizard is visually distinct from the login form, with a clear heading ("Create your first administrator account"). |
| `SELECT COUNT(*)` on every page load could be slow at scale | With proper indexing, this is negligible. The `users` table will have at most tens of rows, not millions. |
