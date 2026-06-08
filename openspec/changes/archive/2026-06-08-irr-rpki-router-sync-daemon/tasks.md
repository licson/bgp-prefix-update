## 1. Project Setup & Infrastructure

- [x] 1.1 Initialize Python project with `pyproject.toml` (Python 3.12+, dependencies: fastapi, uvicorn, asyncpg, scrapli, httpx, apscheduler, jinja2, bcrypt, pyjwt, pydantic)
- [x] 1.2 Create `src/` package layout: `irr_daemon/` with sub-packages `irr/`, `rpki/`, `merge/`, `config/`, `router/`, `web/`, `scheduler/`, `db/`, `vault/`; create `web/` directory for React SPA (Vite + TypeScript)
- [x] 1.3 Create Docker Compose scaffold with `daemon`, `db` (postgres:16), and `routinator` (nlnetlabs/routinator) services
- [x] 1.4 Create `.env.example` with all required environment variables (DATABASE_URL, ROUTINATOR_URL, VAULT_MASTER_KEY, LISTEN_PORT)
- [x] 1.5 Create Dockerfile for the daemon: multi-stage build — stage 1 (node:20-alpine) builds React SPA, stage 2 (python:3.12-slim) installs Python deps and copies React build output
- [x] 1.6 Implement configuration loader: read all settings from environment variables with Pydantic BaseSettings
- [x] 1.7 Add `alembic` for database migrations; configure asyncpg connection
- [x] 1.8 Create initial migration with all tables: `asns`, `prefixes`, `prefix_history`, `routers`, `vault_entries`, `users`, `audit_logs`, `sync_runs`, `bogon_prefixes`, `schedule_config`
- [x] 1.9 Implement auto-migration on daemon startup: run `alembic upgrade head` before starting services
- [x] 1.10 Add health check endpoint (`GET /health`) returning database connectivity and Routinator reachability status

## 2. IRR Whois Client (Single DB)

- [x] 2.1 Implement `IRRdClient` class: TCP socket connection to a single IRR whois server with asyncio
- [x] 2.2 Implement IRRd protocol commands: `_send()`, `_readline()`, `_response()` parsing (A/D/E/F/C response codes)
- [x] 2.3 Implement `!g<ASN>` command: query IPv4 routes by origin, return list of prefixes
- [x] 2.4 Implement `!6<ASN>` command: query IPv6 routes by origin, return list of prefixes
- [x] 2.5 Implement `!i<set>,1` command: recursive AS-SET member expansion, return member list
- [x] 2.6 Implement `!s<src>` command: set source filter for subsequent queries
- [x] 2.7 Implement classful prefix fix: detect and correct prefixes missing `/prefix_length` (ported from irrpt)
- [x] 2.8 Implement IPv6 compression: normalize IPv6 addresses to compressed format after parsing
- [x] 2.9 Add connection timeout (15s), per-command timeout (10s), and automatic reconnect on socket close
- [x] 2.10 Add unit tests for IRRdClient with mock socket responses

## 3. Multi-DB IRR Fetching

- [x] 3.1 Define the 9 IRR database configurations (host, port) as a constant dictionary: RADB, APNIC, RIPE, ARIN, LACNIC, AfriNIC, LEVEL3, NTTCOM, ALTDB
- [x] 3.2 Implement `IRRFetcher` class: create one `IRRdClient` per DB, query all concurrently with `asyncio.gather`
- [x] 3.3 Implement per-DB timeout: if a DB doesn't respond within 10s, log warning and continue with others
- [x] 3.4 Implement per-ASN IRR source override: if ASN config restricts to specific DBs, only query those
- [x] 3.5 Implement direct origin lookup first (`!g`/`!6`), fall back to AS-SET expansion (`!i`) if no routes found
- [x] 3.6 Implement route-set detection: if `!i` response contains `.` without `AS` prefix, treat as direct prefixes
- [x] 3.7 Implement AS-SET recursive expansion: walk member list, resolve each member ASN's routes
- [x] 3.8 Implement cycle detection: maintain a `set()` of visited AS-SET names per fetch cycle, skip duplicates with warning
- [x] 3.9 Implement max recursion depth limit (20): stop expanding and log warning if exceeded
- [x] 3.10 Implement per-DB per-ASN response caching with configurable TTL (in-memory dict per cycle, clears between cycles)
- [x] 3.11 Implement source attribution: return `(prefix, origin_asn, irr_source)` tuple for each fetched prefix
- [x] 3.12 Implement prefix deduplication: merge results from all DBs, deduplicate by `(prefix, origin_asn)`, keep union of source attributions
- [x] 3.13 Add integration tests for multi-DB fetching with mock IRRd servers

## 4. RPKI Integration

- [x] 4.1 Implement `RoutinatorClient` class: async HTTP client (`httpx`) for Routinator API
- [x] 4.2 Implement prefix validation query: send prefix + origin ASN to Routinator, parse validation result (Valid/Invalid/NotFound)
- [x] 4.3 Implement batch validation: query all IRR prefixes for an ASN against Routinator in a single request (or parallel requests)
- [x] 4.4 Implement RPKI-only prefix extraction: parse Routinator's VRP data to find prefixes with Valid ROAs not in IRR
- [x] 4.5 Implement Routinator unavailability handling: catch connection errors, log warning, proceed with IRR-only mode
- [x] 4.6 Add unit tests for RoutinatorClient with mock HTTP responses

## 5. Prefix Merge & Filter

- [x] 5.1 Implement `PrefixMerger` class: take IRR prefixes and RPKI results, apply merge rules
- [x] 5.2 Implement RPKI precedence merge: drop IRR prefixes classified as RPKI Invalid; keep Valid and NotFound; add RPKI-only Valid prefixes
- [x] 5.3 Implement Team Cymru bogon sync: async HTTP fetch of `fullbogons-ipv4.txt` and `fullbogons-ipv6.txt`, store in `bogon_prefixes` table
- [x] 5.4 Implement daily bogon sync schedule (APScheduler interval job)
- [x] 5.5 Implement bogon filtering: drop any prefix matching a bogon entry, record drop reason as "bogon"
- [x] 5.6 Implement last-known-good bogon cache: if Team Cymru sync fails, continue using cached bogon list
- [x] 5.7 Implement max-prefix-length enforcement: drop prefixes more specific than per-ASN configured limits (default /24 v4, /48 v6)
- [x] 5.8 Implement custom exclusion list filtering: drop prefixes matching user-managed exclusions from `asns` config
- [x] 5.9 Implement prefix aggregation in `ProcessPoolExecutor`: (1) remove overlapping prefixes, (2) merge adjacent prefixes
- [x] 5.10 Port aggregation algorithm from irrpt's `aggregate.inc`: sort → overlap removal → neighbor aggregation → repeat until stable
- [x] 5.11 Implement IPv6-aware aggregation: handle IPv6 prefix normalization, compression, and adjacency detection
- [x] 5.12 Add unit tests for merge logic, bogon filtering, max-prefix-length, and aggregation

## 6. Config Generation

- [x] 6.1 Create Jinja2 template for Cisco IOS XR `prefix-set` format
- [x] 6.2 Create Jinja2 template for Juniper JunOS `policy-options prefix-list` format
- [x] 6.3 Create Jinja2 template for Arista EOS `ip prefix-list` / `ipv6 prefix-list` format
- [x] 6.4 Implement `ConfigGenerator` class: render templates with prefix data per ASN per platform
- [x] 6.5 Implement customizable naming format strings: `AS%d-PO` (v4) and `AS%d-PO-v6` (v6) as defaults, configurable per ASN
- [x] 6.6 Implement separate IPv4 and IPv6 prefix-list generation per ASN
- [x] 6.7 Implement config preview: generate config text without pushing, return as string for dashboard display
- [x] 6.8 Add unit tests for config generation with sample prefix data across all three platforms

## 7. Router Deployment

- [x] 7.1 Implement `RouterDeployer` class: manage SSH connections to routers using scrapli async
- [x] 7.2 Implement platform-specific config load commands: IOS XR (`load`), JunOS (`load merge`), EOS (`copy` + configure)
- [x] 7.3 Implement commit command per platform: IOS XR (`commit`), JunOS (`commit and-quit`), EOS (`write memory`)
- [x] 7.4 Implement concurrent push to all non-dry-run routers using `asyncio.gather(return_exceptions=True)`
- [x] 7.5 Implement per-router dry-run mode: load config without committing, capture and return diff output
- [x] 7.6 Implement force-update: re-push full config to a specific router on operator trigger
- [x] 7.7 Implement push result logging: record success/failure with timestamp, router ID, error details in `sync_runs` table
- [x] 7.8 Add integration tests for router deployer with mock SSH sessions

## 8. Encrypted Credential Vault

- [x] 8.1 Implement `VaultManager` class: encrypt/decrypt router credentials using Fernet symmetric encryption (cryptography library)
- [x] 8.2 Implement master key derivation from `VAULT_MASTER_KEY` environment variable (or file via `VAULT_MASTER_KEY_FILE`)
- [x] 8.3 Implement vault CRUD operations: `store(router_id, credentials)`, `retrieve(router_id)`, `delete(router_id)`, `update(router_id, credentials)`
- [x] 8.4 Implement secure memory handling: discard plaintext credentials from memory after SSH session completes
- [x] 8.5 Add unit tests for vault encryption/decryption round-trip

## 9. Web Dashboard — Auth & RBAC

- [x] 9.1 Create FastAPI application with uvicorn entry point; mount built React SPA static files at `/` with `index.html` fallback for client-side routing
- [x] 9.2 Implement `User` model and `users` table: username, bcrypt-hashed password, role (admin/operator/viewer), created_at
- [x] 9.3 Implement `/api/auth/login` endpoint: validate credentials, return JWT token
- [x] 9.4 Implement JWT middleware: validate token on all `/api/*` routes except `/api/auth/login` and `/health`
- [x] 9.5 Implement RBAC middleware: check user role against required role per endpoint (admin=full, operator=manage, viewer=read)
- [x] 9.6 Implement `/api/auth/users` CRUD endpoints (admin only): create user, update role, delete user, list users
- [x] 9.7 Add unit tests for auth and RBAC enforcement

## 10. Web Dashboard — Audit Logging

- [x] 10.1 Implement `AuditLogger` service: record audit entries with user, action, resource, timestamp, details
- [x] 10.2 Implement audit log middleware: automatically log all write operations (POST/PUT/DELETE) with authenticated user info
- [x] 10.3 Implement `/api/audit-logs` endpoint: list audit entries with filters (user, action type, date range, pagination)
- [x] 10.4 Add unit tests for audit log recording and retrieval

## 11. Web Dashboard — ASN/AS-SET Management

- [x] 11.1 Implement `/api/asns` CRUD endpoints: list, create, update, delete ASN entries with AS-SET object, per-ASN DB overrides, max-prefix-length, naming format
- [x] 11.2 Implement `/api/asns/{asn}/prefixes` endpoint: return current prefix list for an ASN with source attributions
- [x] 11.3 Implement `/api/asns/{asn}/diff` endpoint: return prefix changes (added/removed) since last fetch cycle with source attributions
- [x] 11.4 Implement `/api/asns/{asn}/history` endpoint: return prefix change history with pagination
- [x] 11.5 Add integration tests for ASN management API

## 12. Web Dashboard — Router Management

- [x] 12.1 Implement `/api/routers` CRUD endpoints: list, create, update, delete router entries with platform, hostname/IP, dry-run flag
- [x] 12.2 Implement `/api/routers/{id}/status` endpoint: return last push time, result, current config state
- [x] 12.3 Implement `/api/routers/{id}/dry-run` endpoint: toggle dry-run mode for a router
- [x] 12.4 Implement `/api/routers/{id}/preview` endpoint: generate and return config preview without pushing
- [x] 12.5 Implement `/api/routers/{id}/force-update` endpoint: trigger force-update for a specific router
- [x] 12.6 Add integration tests for router management API

## 13. Web Dashboard — Vault Management

- [x] 13.1 Implement `/api/vault` CRUD endpoints: list vault entries (metadata only, no plaintext), create, update, delete credentials for a router
- [x] 13.2 Implement input validation: reject empty credentials, enforce minimum SSH key/password length
- [x] 13.3 Ensure all vault operations are logged in audit log
- [x] 13.4 Add integration tests for vault management API

## 14. Web Dashboard — Exclusion & Schedule Management

- [x] 14.1 Implement `/api/exclusions` CRUD endpoints: list, add, remove custom exclusion prefixes
- [x] 14.2 Implement `/api/bogons/status` endpoint: return last bogon sync time, entry count, and sync status
- [x] 14.3 Implement `/api/bogons/sync` endpoint: trigger manual bogon list sync (operator+)
- [x] 14.4 Implement `/api/schedule` GET/PUT endpoints: read and update cron schedule configuration for fetch and push cycles
- [x] 14.5 Implement `/api/schedule/trigger-fetch` endpoint: manually trigger a fetch cycle
- [x] 14.6 Implement `/api/schedule/trigger-push` endpoint: manually trigger a push cycle
- [x] 14.7 Add integration tests for exclusion and schedule management API

## 15. Web Dashboard — Notifications

- [x] 15.1 Implement `NotificationService`: create in-app notifications for prefix changes, router push results, and system alerts
- [x] 15.2 Implement `/api/notifications` endpoint: list recent notifications (last 50) with type (info/warning/error), timestamp, message
- [x] 15.3 Implement `/api/notifications/{id}/dismiss` endpoint: mark a notification as read
- [x] 15.4 Hook notification creation into fetch cycle (prefix change summary) and push cycle (router push results)
- [x] 15.5 Hook notification creation into system events (bogon sync failure, Routinator outage)
- [x] 15.6 Add unit tests for notification service

## 16. React SPA Frontend

- [x] 16.1 Initialize React project with Vite + TypeScript in `web/` directory; install dependencies: react, react-router-dom, @tanstack/react-query, zustand, MUI (or Ant Design)
- [x] 16.2 Configure Vite dev server to proxy `/api/*` requests to FastAPI backend during development
- [x] 16.3 Implement authentication flow: login page, JWT token storage in memory (not localStorage), automatic token attachment to API requests via React Query/axios interceptor
- [x] 16.4 Implement route protection: React Router wrapper that redirects unauthenticated users to login, enforces role-based route access (admin/operator/viewer)
- [x] 16.5 Implement shared layout: navigation sidebar, top bar with notification bell icon, responsive container
- [x] 16.6 Create ASN management page: table of tracked ASNs with add/delete dialogs, per-ASN configuration modal (DB overrides, max-prefix-length, naming format)
- [x] 16.7 Create prefix diff viewer page: ASN selector, diff display (added/removed/unchanged), source attribution per prefix
- [x] 16.8 Create router management page: table of routers with status indicators, add/delete dialogs, dry-run toggle switch, force-update button
- [x] 16.9 Create dry-run preview page: config diff display for dry-run routers
- [x] 16.10 Create vault management page: list of routers with vault entries, add/update credential dialogs (admin only)
- [x] 16.11 Create exclusion management page: custom exclusion list with add/remove controls, bogon list status display, manual sync trigger
- [x] 16.12 Create schedule management page: current cron config display, edit forms, next run time, manual trigger buttons
- [x] 16.13 Create audit log viewer page: filterable by user, action type, date range with server-side pagination
- [x] 16.14 Create notification panel: dropdown from bell icon, recent notifications with dismiss capability
- [x] 16.15 Create user management page (admin only): list users, add/delete, role assignment
- [x] 16.16 Configure FastAPI to serve React SPA static files: mount built `web/dist/` at `/`, fallback to `index.html` for non-API routes
- [x] 16.17 Add production build step to Dockerfile: `npm run build` in `web/`, copy `web/dist/` into Python container
- [x] 16.18 Add error boundaries and global error handling (toast notifications for API errors, 401 redirect to login)

## 17. Scheduler Integration

- [x] 17.1 Integrate APScheduler into daemon startup: run as background thread alongside uvicorn
- [x] 17.2 Implement fetch cycle job: execute full pipeline (IRR fetch → RPKI validate → merge → filter → aggregate → generate) on cron schedule
- [x] 17.3 Implement push cycle job: push generated configs to all non-dry-run routers on cron schedule
- [x] 17.4 Implement bogon sync job: daily Team Cymru fetch
- [x] 17.5 Implement schedule CRUD: update APScheduler jobs dynamically when operator changes cron expressions via dashboard
- [x] 17.6 Add integration tests for scheduler job execution

## 18. Full Pipeline Integration

- [x] 18.1 Implement `SyncRunner` orchestrator: coordinate full fetch → merge → filter → aggregate → generate → push pipeline
- [x] 18.2 Implement sync run tracking: create `sync_runs` entry at start, update with results and timing at completion
- [x] 18.3 Implement error handling: if any stage fails, log the error, continue with available data, record partial results
- [x] 18.4 Implement `asyncio.gather(return_exceptions=True)` isolation: one ASN failure doesn't abort the entire cycle
- [x] 18.5 Add end-to-end integration test: mock IRR DBs, Routinator, and routers; verify full pipeline produces correct prefix-lists and push results

## 19. Container & Deployment

- [x] 19.1 Finalize Dockerfile: multi-stage build — stage 1 (node) builds React SPA (`npm ci && npm run build` in `web/`), stage 2 (python) installs Python deps and copies built React assets from stage 1, stage 3 (runtime) runs the daemon
- [x] 19.2 Finalize Docker Compose: service dependencies, health checks, volume mounts (pgdata, rpki_cache), port mappings
- [x] 19.3 Add `VAULT_MASTER_KEY_FILE` support for Docker secrets: read key from file path if env var set
- [x] 19.4 Implement startup sequence: wait for PostgreSQL (retry loop), run migrations, wait for Routinator (optional), start scheduler + uvicorn
- [x] 19.5 Create `docker-compose.yml` with persistent volumes for PostgreSQL data and Routinator RPKI cache
- [x] 19.6 Test full stack deployment: `docker compose up -d`, verify health endpoints, verify first fetch cycle completes
- [x] 19.7 Create `README.md` with deployment instructions, environment variable reference, and quick start guide

## 20. Testing & Polish

- [x] 20.1 Set up pytest with async support (`pytest-asyncio`)
- [x] 20.2 Add test fixtures: mock IRRd servers, mock Routinator, mock scrapli SSH, test database
- [x] 20.3 Achieve unit test coverage >80% for core modules (IRRdClient, PrefixMerger, ConfigGenerator, VaultManager)
- [x] 20.4 Add linting and formatting: ruff (lint), black (format), mypy (type check)
- [x] 20.5 Add CI configuration: GitHub Actions workflow for lint, type check, and test
- [x] 20.6 Add logging configuration: structured JSON logging with configurable log level
- [x] 20.7 Add graceful shutdown: handle SIGTERM, cancel running asyncio tasks, close DB connections
