# IRR/RPKI Router Sync Daemon

Container-native Python daemon for multi-DB IRR/RPKI prefix tracking, config generation, and router deployment via SSH.

## Quick Start

```bash
cp .env.example .env
# Edit .env: set VAULT_MASTER_KEY to a secure random string
docker compose up -d
```

The dashboard is available at `http://localhost:8080`.

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | - | PostgreSQL connection string |
| `ROUTINATOR_URL` | Yes | `http://localhost:9556` | Routinator API URL |
| `VAULT_MASTER_KEY` | Yes* | - | Master key for credential encryption |
| `VAULT_MASTER_KEY_FILE` | No | - | Path to Docker secret with master key |
| `LISTEN_PORT` | No | `8080` | Web dashboard listen port |
| `LOG_LEVEL` | No | `info` | Logging level (debug/info/warning/error) |
| `JWT_SECRET` | No | - | JWT signing secret (auto-generated if empty) |

## Architecture

```
                    ┌──────────────────┐
                    │   Web Dashboard  │  React SPA (port 8080)
                    └────────┬─────────┘
                             │ REST API
                    ┌────────▼─────────┐
                    │   FastAPI +      │
                    │   APScheduler    │
                    └───┬────┬────┬────┘
                        │    │    │
              ┌─────────┘    │    └──────────┐
              ▼              ▼               ▼
      ┌────────────┐ ┌────────────┐ ┌──────────────┐
      │  9x IRR DB │ │ Routinator │ │   Routers    │
      │  (whois)   │ │  (RPKI)    │ │  (SSH)       │
      └────────────┘ └────────────┘ └──────────────┘
              │              │
              ▼              ▼
      ┌─────────────────────────┐
      │      PostgreSQL         │
      └─────────────────────────┘
```

## Key Features

- **Multi-DB IRR**: Queries all 9 major IRR databases concurrently (RADB, APNIC, RIPE, ARIN, LACNIC, AfriNIC, LEVEL3, NTTCOM, ALTDB)
- **RPKI Integration**: Validates prefixes against local Routinator; drops RPKI-Invalid prefixes, includes RPKI-only Valid prefixes
- **AS-SET Recursion**: Recursive AS-SET expansion with cycle detection and max depth limit
- **Config Generation**: Platform-specific prefix-list configs for Cisco IOS XR, Juniper JunOS, Arista EOS
- **Router Push**: Async SSH config deployment via scrapli with per-router dry-run mode
- **Dashboard**: React SPA with multi-user RBAC, audit logging, prefix diff viewer, notification panel

## Default Credentials

No default users are created. Use the API to create an initial admin:

```bash
curl -X POST http://localhost:8080/api/auth/users \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <admin-token>" \
  -d '{"username": "admin", "password": "securepass", "role": "admin"}'
```

## Development

```bash
# Backend
pip install -e ".[dev]"
python -m irr_daemon.main

# Frontend
cd web
npm install
npm run dev
```