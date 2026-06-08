## Context

Network operators currently use irrpt (PHP CLI) to fetch IRR prefix data from a single whois server (typically RADB), track changes via CVS, and manually generate router prefix-list configs. This workflow has critical gaps:

- **Single IRR source**: RADB's cross-mirroring is unreliable; some objects exist only in their authoritative RIR or alternate DB
- **No RPKI**: irrpt ignores RPKI entirely, missing an increasingly critical prefix validation layer
- **No automation**: Requires cron + manual config deployment with no dashboard or audit trail
- **No multi-user access**: All management requires CLI access with no RBAC

The new system is a container-native Python daemon that automates the full lifecycle: multi-DB IRR fetch → RPKI validation → prefix merge/filter/aggregate → config generation → SSH router push, all managed via a web dashboard.

### Constraints

- Must deploy via Docker Compose as a single cohesive system
- Python 3.12+ with asyncio as the runtime
- PostgreSQL as the primary datastore (not SQLite — prefix scale grows fast even with few dozen ASNs)
- Routinator as local RPKI validator (external dependency, co-deployed)
- Team Cymru as bogon data source
- Target router platforms: Cisco IOS XR, Juniper JunOS, Arista EOS only

### Stakeholders

- Network engineers: configure ASNs/AS-SETs, review prefix changes, approve router deployments
- NOC staff: monitor sync status, respond to alerts, trigger force-updates
- Security team: audit access, review vault credentials, RBAC enforcement

## Goals / Non-Goals

**Goals:**

- Replace irrpt with a daemon that provides complete IRR coverage by querying all 9 major IRR databases concurrently
- Integrate RPKI validation via Routinator with RPKI precedence in prefix merge
- Automate config generation and router deployment via SSH push
- Provide a web dashboard for management, monitoring, and audit with multi-user RBAC
- Deploy container-natively via Docker Compose
- Support recursive AS-SET expansion with cycle detection (informed by irrpt's logic)
- Track prefix source attribution (which IRR DB each prefix came from)

**Non-Goals:**

- AS-PATH filter generation (out of scope, same as irrpt)
- RPSLng support (not needed for prefix-list management)
- Email or webhook notifications (deferred to later phase; dashboard-only for MVP)
- Multi-tenancy (single organization use)
- Support for router platforms beyond IOS XR, JunOS, Arista EOS
- High availability / replication (single instance deployment)
- External vault integration (HashiCorp Vault, AWS Secrets Manager) — use built-in encrypted vault

## Decisions

### 1. Language: Python with asyncio

**Decision**: Python 3.12+ with asyncio as the primary concurrency model.

**Rationale**: The workload is overwhelmingly I/O-bound (whois queries, HTTP API calls, SSH sessions, database operations). Python's asyncio handles thousands of concurrent I/O operations efficiently. The GIL is not a bottleneck for I/O-bound work. Python's ecosystem provides mature libraries for all required functionality:

- `asyncio` + whois: concurrent multi-DB IRR queries
- `httpx`: async HTTP client for Routinator API and Team Cymru bogon feed
- `scrapli` (async): SSH interaction with Cisco IOS XR, JunOS, Arista EOS
- `asyncpg`: async PostgreSQL driver
- `FastAPI`: async web framework with Pydantic validation, serves React SPA static files
- `React` + `Vite` + `TypeScript`: single-page application frontend
- `APScheduler`: cron-based scheduling

**Alternative considered**: Rust — offers superior performance and single-binary deployment, but lacks mature network automation libraries (no Netmiko/Scrapli equivalent). Building device-specific SSH interaction for three platforms from scratch would be a massive undertaking. The I/O-bound nature of this daemon means Rust's performance advantage doesn't materialize.

### 2. Concurrency Model: Asyncio + ProcessPoolExecutor for CPU Tasks

**Decision**: Use asyncio for all I/O-bound work. Use `ProcessPoolExecutor` only for CPU-bound prefix aggregation and diff calculation.

**Rationale**:

| Task | Bound Type | Approach |
|------|-----------|----------|
| IRR whois queries (9 DBs × many ASNs) | I/O | asyncio — thousands of concurrent connections |
| RPKI Routinator API | I/O | asyncio — concurrent HTTP requests |
| SSH router push | I/O | asyncio via scrapli async |
| Prefix aggregation | CPU | ProcessPoolExecutor — multi-core, GIL-free |
| Diff calculation | CPU | ProcessPoolExecutor — comparing old vs. new prefix sets |
| Web API | I/O | asyncio via FastAPI / uvicorn |

**Alternative considered**: Process-per-ASN for fetching, process-per-router for deployment. Rejected because:

- Whois and SSH are I/O-bound — process overhead exceeds benefit
- Per-process fetching loses shared AS-SET cache (each process redundantly queries the same ASNs when AS-SETs overlap)
- Scrapli/Netmiko objects aren't easily serializable across process boundaries
- At the operator's scale (few dozen ASNs, tens of routers), asyncio is more than sufficient

**Fault isolation**: Use `asyncio.gather(return_exceptions=True)` so one ASN or router failure doesn't crash the entire cycle.

### 3. IRR Fetching: Multi-DB Concurrent Queries with IRRd Protocol

**Decision**: Query all 9 IRR databases concurrently using the IRRd native protocol (`!g`, `!6`, `!i` commands) over TCP, not WHOIS text parsing.

**Rationale**: irrpt uses IRRd protocol commands which are more efficient and structured than parsing WHOIS text output:

- `!g<ASN>` — get IPv4 routes by origin
- `!6<ASN>` — get IPv6 routes by origin
- `!i<set>,1` — recursive member lookup (AS-SET expansion)
- `!s<src>` — set source filter

**Merge strategy**: Query all 9 DBs concurrently for each object. Union all results, deduplicate by `(prefix, origin_asn)`. Track which IRR DB each prefix came from for dashboard source attribution.

**AS-SET handling** (informed by irrpt's `irrquery.inc`):

1. Try direct origin lookup (`!g`/`!6`) first
2. If no routes found, expand AS-SET recursively (`!i<set>,1`)
3. Detect route-sets vs. AS-SETs: route-sets contain direct prefixes (detected by `.` in response without `AS`), AS-SETs contain member ASNs
4. Maintain a cycle-detection set per fetch cycle to prevent infinite loops from circular AS-SET references
5. Cache `!g`/`!6` responses per DB per ASN to avoid redundant queries when AS-SETs share members

**Per-ASN source override**: Dashboard allows restricting specific ASNs to specific DBs when the authoritative source is known (optional optimization).

**Alternative considered**: WHOIS text output parsing. Rejected — IRRd protocol is faster, more reliable, and avoids parsing ambiguity.

### 4. RPKI Integration: Local Routinator with RPKI Precedence

**Decision**: Deploy Routinator as a co-located Docker service. Query its HTTP API for RPKI validation. Merge results with IRR using RPKI precedence.

**Rationale**: RPKI validation requires a local validator for reliability and speed. Routinator is the most widely deployed RPKI relying party software. Its HTTP API provides per-prefix validation status.

**Merge rules**:

| IRR Prefix | RPKI Status | Result |
|-----------|-------------|--------|
| Present | Valid | Keep (IRR source attribution) |
| Present | Invalid | **Drop** (RPKI precedence) |
| Present | NotFound | Keep |
| Absent | Valid | **Add** (RPKI-only prefix, RPKI source attribution) |

**Alternative considered**: Query public RPKI APIs (RIPE Stat, Cloudflare). Rejected — adds external dependency, rate limits, and latency. Local Routinator is the production-standard approach.

### 5. Prefix Filtering: Team Cymru Bogons + Max-Prefix-Length + Aggregation

**Decision**: Three-stage filtering pipeline:

1. **Bogon filter**: Daily sync of Team Cymru `fullbogons-ipv4.txt` and `fullbogons-ipv6.txt`. Any prefix matching a bogon is dropped.
2. **Max-prefix-length filter**: Configurable per-ASN maximum prefix length (e.g., /24 for v4, /48 for v6). More-specific prefixes are dropped.
3. **Aggregation**: Two-phase CPU-parallel aggregation (via ProcessPoolExecutor):
   - Remove overlapping prefixes (e.g., /24 inside /20)
   - Merge adjacent prefixes (e.g., two /24s → one /23)

**Rationale**: Directly mirrors irrpt's `exclusions.inc` + `aggregate.inc` logic, but with bogon auto-sync instead of static `exclusions.conf`.

### 6. Config Generation: Platform-Specific Prefix-Set Templates

**Decision**: Generate prefix-list configs per router platform using Jinja2 templates with customizable naming format strings.

**Naming**: `AS%d-PO` (IPv4), `AS%d-PO-v6` (IPv6) — configurable per ASN via format strings.

**Platform specifics**:

| Platform | Config Construct | Notes |
|----------|-----------------|-------|
| Cisco IOS XR | `prefix-set` | Modern IOS XR prefix container |
| Juniper JunOS | `policy-options prefix-list` | Standard JunOS prefix-list |
| Arista EOS | `ip prefix-list` / `ipv6 prefix-list` | Cisco-compatible syntax |

**Alternative considered**: irrpt's `pfxgen` PHP approach with hardcoded format strings. Rejected — Jinja2 templates are more maintainable and extensible.

### 7. Router Deployment: SSH Push with Scrapli Async

**Decision**: Use scrapli async for SSH config deployment. Push generated configs directly to routers.

**Deployment flow per router**:

1. Generate platform-specific config
2. Connect to router via SSH (scrapli async)
3. If dry-run mode is enabled: load config without committing, capture diff, display in dashboard
4. If dry-run mode is disabled: load and commit config
5. Log result (success/failure) to audit log and dashboard notifications

**Credential vault**: Router SSH credentials (username, key/password) stored encrypted in PostgreSQL. Encryption key derived from a master secret (env var or Docker secret). Vault CRUD operations available via web UI.

**Force-update**: If a push results in incomplete state (e.g., connection dropped mid-commit), operator can trigger force-update to re-push the full config.

**Alternative considered**: Netmiko. Rejected — scrapli provides native async support and better structured output parsing. Netmiko's async wrapper (netmiko-async) adds unnecessary abstraction layers.

### 8. Web Dashboard: FastAPI with Multi-User RBAC

**Decision**: FastAPI + uvicorn as the web server, embedded in the same daemon process as the scheduler.

**Authentication**: Local user database with bcrypt-hashed passwords. JWT tokens for session management.

**RBAC roles**:

| Role | Capabilities |
|------|-------------|
| `admin` | Full access: manage users, vault, schedule, ASNs, routers |
| `operator` | Manage ASNs, routers, trigger syncs, review diffs, toggle dry-run |
| `viewer` | Read-only: view prefixes, diffs, router status, audit logs |

**Audit logging**: Every user action (login, config change, router push, vault update) recorded with user, timestamp, action type, and affected resource.

**Dashboard views**:

- ASN/AS-SET management (add/delete, configure per-ASN DB overrides, max-prefix-length)
- Prefix diff viewer (with IRR source attribution per prefix)
- Router management (add/delete, configure platform, toggle dry-run)
- Router sync status (last push time, success/failure)
- Dry-run config preview (show what would be applied without committing)
- Vault management (CRUD for router credentials)
- Exclusion/bogon list management
- Schedule configuration
- In-app notification panel (prefix changes detected, router push results)
- Audit log viewer

**Frontend**: React single-page application served as static files by FastAPI. The React app communicates with the backend exclusively via the REST API (`/api/*`). FastAPI serves the built React bundle at `/` and falls back to `index.html` for client-side routing. The frontend is built with Vite, TypeScript, and a component library (e.g., MUI or Ant Design) for consistent UI. State management via React Query for server state and Zustand for client state.

### 9. Database: PostgreSQL (Day One)

**Decision**: Use PostgreSQL from the start. No SQLite phase.

**Rationale**: Prefix data scales quickly — a single AS-SET can contain hundreds of member ASNs, each with hundreds of prefixes, multiplied across 9 IRR sources. PostgreSQL handles this scale natively with proper indexing, concurrent access, and JSON columns for flexible metadata.

**Key tables**:

- `asns` — tracked ASNs/AS-SETs with config (DB overrides, max-prefix-length, naming format)
- `prefixes` — current prefix state per ASN with source attribution (IRR DB name or RPKI)
- `prefix_history` — change log per prefix (added/removed, timestamps, sources)
- `routers` — router devices with platform, IP, dry-run flag
- `vault_entries` — encrypted SSH credentials per router
- `users` — dashboard user accounts with hashed passwords and roles
- `audit_logs` — user action audit trail
- `sync_runs` — fetch/push cycle history with status and timing
- `bogon_prefixes` — cached Team Cymru bogon list entries
- `schedule_config` — cron schedule configuration

### 10. Container Deployment: Docker Compose

**Decision**: Deploy as Docker Compose stack with three services:

```yaml
services:
  daemon:
    build: .
    depends_on: [db, routinator]
    ports: ["8080:8080"]
    environment:
      - DATABASE_URL=postgresql://...
      - ROUTINATOR_URL=http://routinator:9556
      - VAULT_MASTER_KEY=${VAULT_MASTER_KEY}
  db:
    image: postgres:16
    volumes: [pgdata:/var/lib/postgresql/data]
  routinator:
    image: nlnetlabs/routinator
    volumes: [rpki_data:/home/routinator/.rpki-cache]
```

**Single container daemon**: The daemon runs both the scheduler (APScheduler) and the web server (uvicorn) in one process. APScheduler runs as a background thread; uvicorn runs on the main async loop. This avoids the complexity of inter-process communication while maintaining responsive web UI during fetch cycles.

**Alternative considered**: Separate scheduler and web containers. Rejected for initial release — single container is simpler to deploy and manage. The asyncio model ensures web requests aren't blocked during fetches (they're concurrent, not sequential). If scaling is needed later, the web server can be extracted to a separate container.

## Risks / Trade-offs

| Risk | Impact | Mitigation |
|------|--------|------------|
| **IRR whois server unavailability** | Incomplete prefix data for a DB | Per-DB timeout (10s), continue with available DBs, log warnings, dashboard shows which DBs were unreachable |
| **AS-SET circular references** | Infinite recursion | Cycle detection set per fetch cycle (same as irrpt's `$done` pattern), max recursion depth limit (20) |
| **RPKI Routinator downtime** | No RPKI validation | Fallback to IRR-only mode with dashboard warning; don't merge RPKI results if Routinator unreachable |
| **SSH router push failure** | Incomplete config deployment | `asyncio.gather(return_exceptions=True)` isolates failures; force-update for recovery; dry-run mode for pre-validation |
| **Vault master key compromise** | All router credentials exposed | Master key from Docker secret or env var; key rotation procedure documented; audit log for all vault access |
| **Prefix aggregation errors** | Incorrect prefix-lists pushed | Aggregation uses well-tested algorithm (ported from irrpt); dry-run mode to preview before push; config diff shown in dashboard |
| **PostgreSQL connection pool exhaustion** | Dashboard or fetch failures | Configure pool size based on concurrency (20 connections default); monitor pool usage in dashboard |
| **IRRd protocol incompatibility** | Some DBs may not support all IRRd commands | Graceful fallback to WHOIS text parsing per-DB if IRRd protocol fails; feature detection per DB |
| **Large prefix sets (1000s)** | Slow aggregation, slow DB writes | ProcessPoolExecutor for aggregation; batched DB inserts via asyncpg `executemany`; pagination in dashboard |
| **Bogon list sync failure** | Stale bogon data | Cache last-known-good bogon list; alert on dashboard if sync fails; manual trigger via dashboard |

## Open Questions

1. **IRRd protocol support across all 9 DBs**: Not all IRR databases may support the full IRRd protocol (`!g`, `!6`, `!i`). Need to verify each DB's capabilities during implementation and implement WHOIS text fallback where needed.
2. **Routinator API endpoint**: Need to confirm the exact API path for prefix validation queries (e.g., `/api/v1/validity?asn=XXX&prefix=X.X.X.X/N` or batch endpoint).
3. **Config rollback strategy**: Should the daemon store previous configs and offer one-click rollback per router, or rely on force-update to re-push the last known good state?
4. **Migration from irrpt**: Should we provide a tool to import existing `irrdb.conf` entries and exclusion lists from an irrpt installation?
