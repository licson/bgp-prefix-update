## 1. Backend: Bootstrap Endpoint

- [x] 1.1 Add `GET /api/auth/bootstrap` endpoint in `routes_auth.py` that queries `SELECT COUNT(*) FROM users` and returns `{ "needsSetup": true }` when count is 0, `{ "needsSetup": false }` otherwise. No authentication required.
- [x] 1.2 Add unit tests for the bootstrap endpoint covering the empty-users and non-empty-users cases.

## 2. Backend: Setup Endpoint

- [x] 2.1 Add `POST /api/auth/setup` endpoint in `routes_auth.py` that accepts `{ username, password }`, creates a user with `role: admin`, and returns `201 Created` with `{ id, username, role }`. Only succeeds when `COUNT(users) = 0`; returns `409 Conflict` otherwise.
- [x] 2.2 Add request validation (Pydantic model) requiring non-empty `username` and `password` fields with minimum length constraints.
- [x] 2.3 Add unit tests for the setup endpoint covering: successful creation, rejection when users exist, concurrent request handling (first wins, second gets 409), and validation errors.

## 3. Backend: Last-Admin Deletion Safeguard

- [x] 3.1 Modify `DELETE /api/auth/users/{user_id}` in `routes_auth.py` to check if the target user is the last remaining admin. If so, return `409 Conflict` with a descriptive message.
- [x] 3.2 Add unit tests for the deletion safeguard: reject deletion of last admin, allow deletion when other admins exist.

## 4. Frontend: Bootstrap Status Check

- [x] 4.1 Add a `useBootstrapQuery` hook (or equivalent React Query query) in the frontend that fetches `GET /api/auth/bootstrap` on app mount and returns `needsSetup` boolean.
- [x] 4.2 Modify `App.tsx` to conditionally render `<SetupWizard />` when `needsSetup` is `true`, `<Login />` when `needsSetup` is `false` and no token exists, and `<Layout>` when a token is present. Add a loading state while the bootstrap query is in flight.

## 5. Frontend: SetupWizard Page

- [x] 5.1 Create `web/src/pages/SetupWizard.tsx` with a form containing username, password, and password confirmation fields.
- [x] 5.2 Add client-side validation: password and confirmation must match, all fields required, minimum password length.
- [x] 5.3 On form submission, call `POST /api/auth/setup` with `{ username, password }`. On success, redirect to the login page. On `409`, show an error message and redirect to login. On other errors, display the error inline.
- [x] 5.4 Style the SetupWizard page consistently with the existing Login page (same MUI Card layout, same dimensions).

## 6. Integration & End-to-End Verification

- [x] 6.1 Start the full stack with an empty database and verify the setup wizard appears at the root URL.
- [x] 6.2 Complete the setup wizard and verify the user is redirected to the login page.
- [x] 6.3 Log in with the newly created admin credentials and verify the dashboard loads.
- [x] 6.4 Verify `GET /api/auth/bootstrap` returns `{ "needsSetup": false }` after setup.
- [x] 6.5 Attempt to delete the last admin user and verify the `409` safeguard works.
- [x] 6.6 Rebuild the Docker image with `docker compose up -d --build daemon` and repeat steps 6.1–6.5 inside the container.
