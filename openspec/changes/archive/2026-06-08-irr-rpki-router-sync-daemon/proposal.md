## Why

Network operators who rely on IRR-based prefix filtering currently use irrpt — a PHP CLI tool that fetches prefixes from a single IRR whois server, tracks changes via CVS, and generates router prefix-list configs. This approach has critical shortcomings:

1. **Single-source IRR dependency**: Relying on RADB's cross-mirroring is unreliable — some AS-SETs and route objects only exist in their authoritative RIR or alternate DB (ALTDB, NTTCOM), and mirror lag causes stale data.
2. **No RPKI integration**: irrpt ignores RPKI entirely. As RPKI adoption grows, operators need RPKI ROA validation alongside IRR to filter RPKI-Invalid prefixes and include RPKI-only routes.
3. **No daemon mode**: irrpt requires cron + manual config deployment. There is no dashboard, no push automation, and no audit trail.
4. **No multi-user management**: Adding/removing ASNs, reviewing changes, and deploying configs all require CLI access with no role-based access control or audit logging.

This change creates a container-native Python daemon that replaces irrpt with automated, multi-source IRR/RPKI prefix tracking, config generation, and direct router deployment — managed through a web dashboard.

## What Changes

- Introduce a Python asyncio daemon that concurrently queries all 9 major IRR databases (RADB, APNIC, RIPE, ARIN, LACNIC, AfriNIC, LEVEL3, NTTCOM, ALTDB) using the IRRd protocol, with recursive AS-SET expansion and cycle detection
- Add RPKI integration by querying a locally deployed Routinator instance; merge RPKI ROA results with IRR prefixes using RPKI precedence (drop Invalid, keep Valid/NotFound + RPKI-only prefixes)
- Implement multi-source prefix deduplication by `(prefix, origin_asn)` with per-prefix IRR source attribution
- Add bogon prefix filtering using daily-synced Team Cymru bogon lists (v4 + v6)
- Implement neighboring prefix aggregation (overlapping removal + adjacent merging) via ProcessPoolExecutor for CPU parallelism
- Generate platform-specific prefix-list configs (`AS%d-PO` / `AS%d-PO-v6`) for Cisco IOS XR, Juniper JunOS, and Arista EOS
- Push generated configs to routers via SSH using scrapli async, with per-router dry-run toggle and force-update recovery
- Provide an encrypted credential vault for router SSH credentials, managed through the web UI
- Build a FastAPI backend with multi-user RBAC, audit logging, and a React single-page application frontend for prefix diff viewer with source attribution, router sync status, dry-run config preview, and in-app notifications
- Deploy as a container-native system using Docker Compose (daemon + PostgreSQL + Routinator), with multi-stage Docker build for React SPA frontend
- Support configurable cron-based fetch/update scheduling

## Capabilities

### New Capabilities

- `irr-fetching`: Multi-DB IRR whois queries using IRRd protocol (!g, !6, !i), recursive AS-SET expansion with cycle detection, route-set discrimination, per-DB response caching with TTL, and source attribution per prefix
- `rpki-validation`: RPKI ROA validation via local Routinator HTTP API, prefix validity classification (Valid, Invalid, NotFound), and RPKI-only prefix extraction
- `prefix-merge-filter`: Merge IRR and RPKI prefix sets with RPKI precedence, deduplication by (prefix, origin_asn), Team Cymru bogon filtering (v4+v6 daily sync), max-prefix-length enforcement per ASN, and CPU-parallel prefix aggregation via ProcessPoolExecutor
- `config-generation`: Platform-specific prefix-list config generation for Cisco IOS XR, Juniper JunOS, and Arista EOS, with customizable naming format strings (AS%d-PO / AS%d-PO-v6)
- `router-deploy`: Async SSH config push via scrapli, per-router dry-run mode toggle, force-update recovery, encrypted credential vault with web UI management
- `web-dashboard`: FastAPI backend with React SPA frontend; multi-user RBAC authentication, audit logging for all user actions, ASN/AS-SET management, prefix diff viewer with source attribution, router sync status, dry-run config preview, exclusion list management, cron schedule configuration, vault management, and in-app notifications
- `scheduling`: Configurable cron-based fetch and deployment scheduling, with support for manual trigger via dashboard
- `container-deployment`: Docker Compose deployment with daemon, PostgreSQL, and Routinator services; single-container daemon with embedded scheduler and web server

### Modified Capabilities

_None_ — this is a new project.

## Impact

- **New codebase**: Entire Python project from scratch (no existing code to modify)
- **Dependencies**: PostgreSQL (day one), Routinator (RPKI validator), Python 3.12+ with asyncio, FastAPI, scrapli, asyncpg, APScheduler
- **Infrastructure**: Docker Compose deployment required; network access to 9 IRR whois servers, Routinator API, Team Cymru bogon feed, and target routers via SSH
- **Security**: Encrypted vault stores SSH credentials for router access; web dashboard requires authentication; all actions are audit-logged
- **Operational**: Replaces existing irrpt-based workflow; migration path needed for irrdb.conf entries and exclusion lists
