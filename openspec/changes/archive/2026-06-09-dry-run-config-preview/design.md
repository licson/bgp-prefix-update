## Context

The current dry-run implementation has two issues:

1. **Backend**: For Juniper JunOS routers, `dry_run=True` in `RouterDeployer.push_config` (`deployer.py:78-94`) still establishes an SSH connection, loads the config, captures the diff via `show | compare`, and rolls back with `rollback 0`. For Cisco IOS XR and Arista EOS, no connection is made and the config text is returned directly. The behavior is inconsistent and wastes resources (SSH handshake, router CPU cycles).

2. **Frontend**: The `RouterManagement.tsx` page shows a "Force Update" button for all routers regardless of dry-run state. When clicked on a dry-run router, it connects via SSH just to roll back (for Junos), or returns config text that the user never sees (for EOS/IOS XR). The existing `GET /api/routers/{id}/preview` endpoint generates the config but the UI never calls it.

Additionally, generated config output for an ASN with hundreds of prefixes can easily exceed 1,000–5,000 lines. Rendering this as a plain `<pre>` block in a dialog would create thousands of DOM nodes, causing browser lag on scroll and copy.

## Goals / Non-Goals

**Goals:**

- Eliminate all SSH connections for dry-run routers — return generated config text directly.
- Add a "Preview Config" button on the Router Management page for dry-run routers.
- Display config output in a virtualized code block that stays performant for 10,000+ lines.
- Show line count, copy-to-clipboard, and a clear "dry-run / not committed" indicator.

**Non-Goals:**

- Changing the behavior of non-dry-run routers or force-update flows.
- Adding syntax highlighting or a full code editor (Monaco/Ace).
- Modifying the push cycle in `sync_runner.py.run_push_cycle` — only `push_single_router` and the force-update task path.
- Persisting preview results in the database.

## Decisions

### 1. Skip all SSH in dry-run mode

**Rationale**: The current Junos-specific SSH-dry-run path is inconsistent, slower, and requires vault credentials. Returning config text directly matches what EOS/IOS XR already do and eliminates credential dependency for dry-run.

**Approach**: In `RouterDeployer.push_config`, when `dry_run=True`, immediately return `PushResult(success=True, dry_run=True, diff=config_text)` regardless of platform. Remove the Junos-specific SSH block.

**Alternative considered**: Keeping the Junos SSH-dry-run path and adding a "skip connection" config flag. Rejected — the whole point of dry-run is to preview without side effects; connecting to the router is a side effect.

### 2. Force-update on dry-run router returns preview

**Rationale**: Currently, force-update on a dry-run router creates a background task, connects to the router (or skips for non-Junos), and returns a result the frontend ignores. Instead, the force-update task for dry-run routers should immediately resolve with the config preview text.

**Approach**: In `SyncRunner.push_single_router`, if `dry_run=True` (i.e., `force=False` and `router["dry_run"]` is true), skip vault credential lookup entirely and return `{"dry_run": True, "config_text": config_text, "success": True}` without calling `deployer.push_config`. The frontend will display this config in the task result area.

**Alternative considered**: Reusing the existing `GET /api/routers/{id}/preview` endpoint. It already generates config text — but it's not task-aware and would need a new query. The force-update task already generates config text internally, so returning it directly avoids duplication.

### 3. Virtualized rendering with `@tanstack/react-virtual`

**Rationale**: The project already uses `@tanstack/react-query`, so adding `react-virtual` from the same ecosystem is natural. It's ~3KB gzipped, has no additional dependencies, and handles variable row heights well. The config text is split by newlines into an array of strings, and only visible rows are rendered.

**Approach**:
- Add `@tanstack/react-virtual` to `web/package.json`.
- Create a reusable `VirtualizedCodeBlock` component that takes a string, splits it into lines, and renders with `useVirtualizer`.
- The component wraps lines in a `<Box>` styled as a monospace code block with `overflow: auto`, `maxHeight`.
- A header shows line count, a copy button, and "dry-run / not committed" badge.
- The preview dialog uses MUI `<Dialog>` with `maxWidth="lg"` and `fullWidth`.

**Alternative considered**: Using `@monaco-editor/react` for built-in virtualization + syntax highlighting. Rejected — adds ~1MB to the bundle for a display-only use case. Monaco's editor overhead is unnecessary when the user only needs to read/copy the config.

**Alternative considered**: Using CSS-only `overflow: auto` with `max-height`. Rejected — all DOM nodes would still be rendered. A config with 10,000 lines would create 10,000 DOM elements, causing lag on scroll and copy.

### 4. UI: "Preview Config" replaces "Force Update" for dry-run routers

**Rationale**: When a router is in dry-run mode, "Force Update" is misleading — no update is being forced. A "Preview Config" button is clearer about what happens: the generated config is fetched and displayed.

**Approach**: In `RouterManagement.tsx`, when `r.dry_run === true`:
- Replace the `PlayArrow` force-update icon with a `Preview` icon button.
- The button calls `GET /api/routers/${id}/preview` and opens the preview dialog with the returned config text.
- No background task is created for dry-run routers.
- The dry-run toggle and force-update (for non-dry-run) buttons remain unchanged.

## Risks / Trade-offs

| Risk | Mitigation |
|---|---|
| **`@tanstack/react-virtual` version compatibility** with React 18 and MUI 6 | Pin to `^3.0.0` which supports React 18. Test in dev before building. |
| **Config preview on router with no prefixes** returns empty output | Show a "No prefixes configured — config is empty" message in the dialog. |
| **Very long lines** (e.g., a single 10KB line of config) still create large DOM nodes per visible row | Set `estimateSize` based on average line length. If single lines are extremely long, the browser still handles them natively since only ~50 lines are in the DOM. |
| **Copy to clipboard on very large config** (>100KB) may briefly block the main thread | Use `navigator.clipboard.writeText()` which is async. For truly large output (>1MB), consider a "Download as file" fallback. |
| **Preview dialog too small** for meaningful config review | Default to `fullWidth=True, maxWidth="lg"` so the dialog takes ~80% of viewport width. |

## Migration Plan

1. Deploy backend changes (dry-run SSH removal, force-update returns config text for dry-run).
2. Rebuild and deploy frontend with `@tanstack/react-virtual` dependency and preview dialog.
3. The SPA is served from the same container, so the full stack deploys in one `docker compose up -d --build daemon`.

Rollback: Revert the commit and rebuild. The old backend still works with the new frontend (it just won't show the preview dialog button). The old frontend will still display the Router Management table correctly.