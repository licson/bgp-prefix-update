## Purpose

Container-native deployment via Docker Compose, with multi-stage Docker build for the daemon serving both the backend and the React SPA frontend.

## Requirements

### Requirement: Docker Compose Deployment
The system SHALL be deployable via Docker Compose with three services: the Python daemon, PostgreSQL, and Routinator.

#### Scenario: Deploy with Docker Compose
- **WHEN** an operator runs `docker compose up -d` in the project directory
- **THEN** the system SHALL start the daemon, PostgreSQL, and Routinator containers
- **AND** the daemon SHALL be accessible on the configured port (default 8080)

#### Scenario: Daemon waits for dependencies
- **WHEN** the daemon container starts before PostgreSQL is ready
- **THEN** the daemon SHALL wait and retry the database connection
- **AND** not crash due to transient connection failures

### Requirement: Container Configuration via Environment Variables
The system SHALL configure all runtime settings via environment variables, including database URL, Routinator URL, vault master key, and listen port.

#### Scenario: Configure via environment
- **WHEN** the daemon starts with `DATABASE_URL=postgresql://user:pass@db:5432/irrpt`
- **THEN** the system SHALL connect to the specified PostgreSQL instance

#### Scenario: Vault master key from Docker secret
- **WHEN** `VAULT_MASTER_KEY_FILE=/run/secrets/vault_key` is set
- **THEN** the system SHALL read the vault master key from the specified file path

### Requirement: React SPA Static File Serving
The daemon SHALL serve the built React single-page application as static files, with client-side routing fallback to `index.html` for all non-API routes.

#### Scenario: Serve React SPA
- **WHEN** a user accesses the dashboard at the root URL `/`
- **THEN** the daemon SHALL serve the React SPA's `index.html` from the built static files
- **AND** the React app SHALL render the login page

#### Scenario: Client-side routing fallback
- **WHEN** a user navigates to `/asns` or `/routers` directly via the browser address bar
- **THEN** the daemon SHALL serve `index.html` (not a 404)
- **AND** the React router SHALL handle the route on the client side

### Requirement: Multi-Stage Docker Build
The Dockerfile SHALL use a multi-stage build: first stage builds the React SPA with Node.js, second stage builds the Python environment, and the final runtime stage combines the Python app with the built React static files.

#### Scenario: Build and serve React SPA
- **WHEN** the Docker image is built
- **THEN** the React SPA SHALL be compiled with `npm run build` in a Node.js build stage
- **AND** the built assets SHALL be copied into the Python runtime stage

### Requirement: Database Migration on Startup
The system SHALL run database migrations automatically on daemon startup to ensure the schema is up to date. The schema includes tables for users, ASNs, routers, prefixes, prefix history, sync runs, audit logs, vault entries, bogon prefixes, custom exclusions, schedule config, notifications, and background tasks.

#### Scenario: Fresh deployment with empty database
- **WHEN** the daemon starts for the first time against an empty PostgreSQL database
- **THEN** the system SHALL create all required tables and indexes
- **AND** the daemon SHALL become operational

#### Scenario: Schema update on upgrade
- **WHEN** the daemon starts with a newer version that requires schema changes
- **THEN** the system SHALL apply the necessary migrations
- **AND** preserve existing data

#### Scenario: Background tasks table migration
- **WHEN** the daemon starts with the background_tasks migration (0003)
- **THEN** the system SHALL create the background_tasks table with columns: id, task_type, status, progress, message, result, error, triggered_by, created_at, started_at, completed_at
- **AND** create an index on (task_type, status) for efficient duplicate-prevention queries

### Requirement: Persistent Data Volumes
The system SHALL use Docker volumes for PostgreSQL data and Routinator RPKI cache to persist data across container restarts.

#### Scenario: Container restart preserves data
- **WHEN** the PostgreSQL container restarts
- **THEN** all prefix data, user accounts, audit logs, and vault entries SHALL be preserved

#### Scenario: Routinator cache persistence
- **WHEN** the Routinator container restarts
- **THEN** the RPKI cache SHALL be preserved
- **AND** Routinator SHALL NOT need to re-sync the entire RPKI repository