## Why

When a router has dry-run mode enabled, the system still establishes an SSH connection (for Junos) to load config, capture a diff, and roll back — wasting time and requiring credentials. Operators have no way to preview the generated config in the UI without triggering a push, and when config output spans thousands of lines the browser lags from DOM overload.

## What Changes

- **Backend**: Modify `RouterDeployer.push_config` to skip all SSH connections when `dry_run=True`. Return the generated config text directly as the "diff" regardless of platform.
- **Backend**: Expose the config preview for dry-run routers in the force-update task result so the frontend can display what would have been pushed.
- **Frontend**: Replace the "Force Update" button for dry-run routers with a "Preview Config" button that fetches and displays the generated config.
- **Frontend**: Render config output in a virtualized `<pre>` block using `@tanstack/react-virtual` to handle arbitrarily long output without DOM bloat or lag.
- **Frontend**: Display the line count, a "Copy to clipboard" button, and a scrollable dialog for the config preview.

## Capabilities

### New Capabilities

- `dry-run-preview`: Config preview display for dry-run routers with virtualized rendering for long output.

### Modified Capabilities

- `router-deploy`: The per-router dry-run mode requirement changes from "push config, load without commit, capture diff" to "do not connect to router at all; return the generated config text directly."
- `web-dashboard`: The dry-run config preview requirement adds virtualized rendering to handle output exceeding thousands of lines without browser lag.

## Impact

- **Backend** (`src/irr_daemon/router/deployer.py`): `push_config` dry-run path — remove SSH connection logic for Junos; return config text for all platforms.
- **Backend** (`src/irr_daemon/sync_runner.py`): `push_single_router` — when dry-run, return config_text without requiring vault credentials.
- **Backend** (`src/irr_daemon/web/routes_routers.py`): Force-update task for dry-run routers returns preview config in result.
- **Frontend** (`web/`): Add `@tanstack/react-virtual` dependency. RouterManagement page adds config preview dialog with virtualized rendering.
- **Specs**: Update `router-deploy` spec (dry-run behavior) and `web-dashboard` spec (virtualized config preview).