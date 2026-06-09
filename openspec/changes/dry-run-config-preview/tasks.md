## 1. Backend: Remove SSH from Dry-Run Path

- [x] 1.1 Modify `RouterDeployer.push_config` in `router/deployer.py` to return `PushResult(success=True, dry_run=True, diff=config_text)` immediately when `dry_run=True`, removing the Junos-specific SSH block
- [x] 1.2 Clean up unused imports and code paths in `deployer.py` that were exclusive to the Junos dry-run path (no cleanup needed — all remaining code is still used for non-dry-run pushes)

## 2. Backend: Return Config Preview from Force-Update for Dry-Run Routers

- [x] 2.1 Modify `SyncRunner.push_single_router` in `sync_runner.py` to check `dry_run` before attempting vault credential lookup — if dry-run, return config text directly without calling `deployer.push_config`
- [x] 2.2 Update `routes_routers.py` force-update handler to return config preview immediately for dry-run routers instead of creating a background task

## 3. Frontend: Add Virtualized Code Rendering

- [x] 3.1 Install `@tanstack/react-virtual` (pin `^3.0.0`) as a dependency via `npm install`
- [x] 3.2 Create `web/src/components/VirtualizedCodeBlock.tsx` component that accepts a `code: string` prop, splits into lines, and renders with `useVirtualizer` — only visible lines in the DOM
- [x] 3.3 Include a header bar in `VirtualizedCodeBlock` showing total line count, a "Copy" button (using `navigator.clipboard.writeText`), and a monospace `<pre>`-styled container
- [x] 3.4 Add a "dry-run / NOT committed" badge indicator to the header

## 4. Frontend: Config Preview Dialog

- [x] 4.1 Create `web/src/components/ConfigPreviewDialog.tsx` component with MUI `<Dialog>` using `maxWidth="lg"` and `fullWidth`
- [x] 4.2 Fetch config preview from `GET /api/routers/{id}/preview` when the dialog opens
- [x] 4.3 Display the returned config text inside the `VirtualizedCodeBlock` component
- [x] 4.4 Show loading state while fetching, error alert on failure, and empty state when config is empty

## 5. Frontend: Update Router Management Page

- [x] 5.1 In `RouterManagement.tsx`, conditionally render a "Preview Config" button (with `Visibility` icon) instead of the "Force Update" (`PlayArrow`) button when `r.dry_run === true`
- [x] 5.2 Add state to manage the preview dialog open/close and selected router
- [x] 5.3 Wire the preview button to open the dialog and fetch the config for that router

## 6. Verify & Build

- [x] 6.1 Run `npm run build` (TypeScript + Vite) in `web/` to verify frontend compiles
- [x] 6.2 Run any existing Python tests (`pytest`) to verify backend changes don't break push behavior — 104 passed
- [x] 6.3 Run `docker compose build daemon` to verify the full stack builds