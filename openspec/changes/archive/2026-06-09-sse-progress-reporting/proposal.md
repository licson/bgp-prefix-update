## Why

Current SSE task progress reporting has several gaps: the SSE endpoint polls the database every 1 second instead of using true event-driven push, scheduled (cron) fetch and push cycles have no `background_tasks` rows and thus no progress tracking, bogon sync is fire-and-forget from the frontend, progress messages lack granularity (no per-router push detail, no ASN names), the notification panel only shows persisted notifications without running task progress, and task progress state is lost on route navigation or page reload.

## What Changes

- Replace SSE endpoint's 1-second DB polling with an event-driven broadcast channel using per-task in-process queues
- Wire scheduler cron jobs to create `background_tasks` rows with progress callbacks so scheduled runs are trackable via SSE
- Add granular progress callbacks during push cycle: per-router connection, config generation, push, and result status
- Add per-ASN names to fetch cycle progress messages
- Add frontend bogon sync SSE progress tracking (currently fire-and-forget)
- Show currently running background tasks with live progress bars in the notification panel (bell menu)
- Persist task progress state across route navigation using a global Zustand store, with re-hydration from the API on page reload
- Add `status` query parameter filter to `GET /api/tasks` endpoint

## Capabilities

### New Capabilities
- `task-progress-sse`: Real-time task progress streaming via server-sent events with event-driven push (no polling), covering all task types including scheduled runs with granular per-step progress reporting

### Modified Capabilities
- `scheduling`: Scheduled fetch, push, and bogon-sync jobs now create background_tasks rows and report progress via SSE
- `web-dashboard`: Frontend notification panel displays running tasks with live progress bars; task progress persists across route changes via global Zustand store

## Impact

- **Backend**: `routes_tasks.py` (SSE endpoint rewrite with event bus), `tasks.py` (TaskManager emits events), `sync_runner.py` (granular progress callbacks with per-router push steps, ASN names), `routes_exclusions.py` (bogon sync task progress), `routes_routers.py` (force-update uses enhanced progress), `scheduler/manager.py` (cron jobs create task records)
- **Frontend**: `Schedule.tsx` (use global task store), `RouterManagement.tsx` (use global task store), `Exclusions.tsx` (bogon sync SSE tracking), `NotificationPanel.tsx` (running tasks section with progress bars, badge count), `Layout.tsx` (dynamic badge count), new `store/tasks.ts` (global task progress Zustand store)
- **API**: `GET /api/tasks` gains optional `status` query parameter (backward-compatible). SSE event format may gain additional fields (backward-compatible)
- **Database**: No schema changes