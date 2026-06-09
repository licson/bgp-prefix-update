## ADDED Requirements

### Requirement: Bootstrap status endpoint
The system SHALL expose an unauthenticated `GET /api/auth/bootstrap` endpoint that returns a JSON object with a `needsSetup` boolean field. The value SHALL be `true` when the `users` table contains zero rows, and `false` otherwise.

#### Scenario: No users exist
- **WHEN** the `users` table contains zero rows
- **THEN** `GET /api/auth/bootstrap` returns `{ "needsSetup": true }` with HTTP status `200`

#### Scenario: At least one user exists
- **WHEN** the `users` table contains one or more rows
- **THEN** `GET /api/auth/bootstrap` returns `{ "needsSetup": false }` with HTTP status `200`

### Requirement: Setup endpoint creates first admin
The system SHALL expose an unauthenticated `POST /api/auth/setup` endpoint that accepts a JSON body with `username` (string) and `password` (string) fields. The endpoint SHALL create a new user with `role: admin` in the `users` table. The endpoint SHALL only succeed when the `users` table contains zero rows. On success, the endpoint SHALL return HTTP `201 Created` with the created user object (`id`, `username`, `role`). On failure due to existing users, the endpoint SHALL return HTTP `409 Conflict` with a descriptive error message. The endpoint SHALL NOT return a JWT token or session credentials.

#### Scenario: Successful first user creation
- **WHEN** the `users` table contains zero rows and a valid `POST /api/auth/setup` request is received with `username: "admin"` and `password: "securepass123"`
- **THEN** a new user is created with `username: "admin"`, `role: "admin"`, and a bcrypt-hashed password, and the response is HTTP `201` with `{ "id": <new_id>, "username": "admin", "role": "admin" }`

#### Scenario: Setup rejected when users already exist
- **WHEN** the `users` table contains one or more rows and a `POST /api/auth/setup` request is received
- **THEN** the response is HTTP `409` with a message indicating setup has already been completed

#### Scenario: Concurrent setup requests
- **WHEN** two `POST /api/auth/setup` requests arrive simultaneously while the `users` table is empty
- **THEN** the first request succeeds with HTTP `201` and the second request fails with HTTP `409`

#### Scenario: Missing required fields
- **WHEN** a `POST /api/auth/setup` request is received without `username` or `password`
- **THEN** the response is HTTP `422` with validation error details

### Requirement: Setup wizard replaces login when bootstrap is needed
The frontend SHALL fetch the bootstrap status on application mount. When `needsSetup` is `true`, the frontend SHALL render a SetupWizard page instead of the Login page. The SetupWizard SHALL collect username, password, and password confirmation. The SetupWizard SHALL validate that password and confirmation match before submitting. On successful setup, the frontend SHALL redirect the user to the login page.

#### Scenario: Fresh deployment shows setup wizard
- **WHEN** the application loads and `GET /api/auth/bootstrap` returns `{ "needsSetup": true }`
- **THEN** the SetupWizard page is rendered instead of the Login page

#### Scenario: Setup wizard creates admin and redirects to login
- **WHEN** the user fills in username, password, and matching password confirmation, then submits
- **THEN** `POST /api/auth/setup` is called, and on success, the user is redirected to the login page

#### Scenario: Password mismatch validation
- **WHEN** the user enters a password and confirmation that do not match
- **THEN** the SetupWizard displays a validation error and does not submit the form

#### Scenario: Setup already completed
- **WHEN** the user submits the setup form but the backend returns `409 Conflict`
- **THEN** the frontend displays an error message indicating setup has already been completed and redirects to the login page

### Requirement: Prevent deletion of last admin user
The `DELETE /api/auth/users/{user_id}` endpoint SHALL reject requests to delete a user if that user is the last remaining user with the `admin` role. The endpoint SHALL return HTTP `409 Conflict` with a descriptive error message.

#### Scenario: Attempt to delete the last admin
- **WHEN** there is exactly one user with `role: admin` and a `DELETE /api/auth/users/{user_id}` request targets that user
- **THEN** the response is HTTP `409` with a message indicating the last admin cannot be deleted

#### Scenario: Delete admin when other admins exist
- **WHEN** there are two or more users with `role: admin` and a `DELETE /api/auth/users/{user_id}` request targets one of them
- **THEN** the deletion proceeds normally and the response is HTTP `200`
