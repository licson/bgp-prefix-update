## 1. Backend: Event Bus & SSE Rewrite

- [x] 1.1 Add per-task `asyncio.Queue` registry to `TaskManager` in `src/irr_daemon/web/tasks.py`; push events from `update_progress`, `complete_task`, `fail_task`
- [x] 1.2 Rewrite SSE endpoint in `src/irr_daemon/web/routes_tasks.py` to consume from the task queue instead of polling DB every 1s, with 1s keepalive fallback
- [x] 1.3 **Refactor to per-subscriber queues**: Change `_subscribers` from `dict[int, asyncio.Queue]` (shared queue per task) to `dict[int, list[asyncio.Queue]]` (list of queues per task, one per SSE client). Add `subscribe(task_id)` returning a new queue and `unsubscribe(task_id, queue)` removing the specific queue.
- [x] 1.4 **Race condition mitigation**: After `subscribe()`, re-read task from DB. If already completed, push synthetic terminal event into the subscriber's queue. If running, push synthetic running event for immediate feedback.

## 2. Backend: Scheduler Task Tracking

- [x] 2.1 Update `SchedulerManager._fetch_job`, `_push_job`, `_bogon_sync_job` in `src/irr_daemon/scheduler/manager.py` to create `background_tasks` rows via `TaskManager` and wire progress callbacks
- [x] 2.2 Add `status` query parameter filter to `GET /api/tasks` in `list_tasks()` and the route handler
- [x] 2.3 **Refactor `_bogon_sync_job` to reuse shared runner**: Replace duplicated bogon sync logic with a deferred import of `_run_bogon_sync_bg` from `routes_exclusions.py`, avoiding circular dependency issues

## 3. Backend: Granular Progress Callbacks

- [x] 3.1 Add per-router progress steps to `run_push_cycle` in `src/irr_daemon/sync_runner.py`: connecting, generating config, pushing, with per-router name in message
- [x] 3.2 Add ASN names to fetch cycle progress messages in `run_fetch_cycle` in `src/irr_daemon/sync_runner.py`
- [x] 3.3 **Add step parameter to progress callbacks**: `_make_progress_cb` now accepts `step: Optional[str] = None` and forwards it to `task_manager.update_progress(step=step)` in both `routes_exclusions.py` and `routes_routers.py`
- [x] 3.4 **Bogon sync granular progress**: Add progress calls to `_run_bogon_sync_bg` for download phase (5-20%), clearing phase (30%), and insert phase (40-95% with batch progress). Replace per-row `conn.execute(INSERT)` with batch `conn.executemany()` at 500 rows/batch for performance.
- [x] 3.5 **Push cycle composite progress**: Replace single `push_to_routers()` with concurrent `push_config()` calls via `asyncio.as_completed`, reporting per-completion progress. Use composite total (`total_routers * 2`) to split progress evenly: prep 0-50%, push 50-100%.

## 4. Frontend: Global Task State Store

- [x] 4.1 Create `web/src/store/tasks.ts` Zustand store with `activeTasks` map, `subscribe(taskId)` (opens EventSource, processes events), `unsubscribe(taskId)`, and auto-rehydration via `GET /api/tasks?status=running`
- [x] 4.2 **Auth-aware rehydration**: Replace module-level rehydration (runs once on import) with `useAuthStore.subscribe()` to rehydrate when token transitions from null to non-null (after login). Also handle logout by closing all EventSource connections and clearing `activeTasks`.

## 5. Frontend: NotificationPanel Running Tasks

- [x] 5.1 Update `web/src/components/NotificationPanel.tsx` to show a "Running Tasks" section above notifications with `LinearProgress` bar, step message, and task type label for each active task; hide section when idle
- [x] 5.2 Update `web/src/components/Layout.tsx` bell badge count to reflect `activeTasks.size` from the global store

## 6. Frontend: Page Refactoring

- [x] 6.1 Refactor `web/src/pages/Schedule.tsx` to read `activeTasks` from global store instead of local `useState`; keep local logic for trigger buttons
- [x] 6.2 Refactor `web/src/pages/RouterManagement.tsx` to read `activeTasks` from global store instead of local `useState`
- [x] 6.3 Add bogon sync SSE tracking in `web/src/pages/Exclusions.tsx` using the global task store's `subscribe()`

## 7. Backend: TaskManager Singleton Refactor

- [x] 7.1 **Implement `get_task_manager(pool)` singleton**: Add module-level `_task_manager_instance` variable and `get_task_manager(pool)` factory in `tasks.py`. Lazily create and cache the singleton instance.
- [x] 7.2 **Update all callers**: Replace `TaskManager(pool)` with `get_task_manager(pool)` in `routes_exclusions.py`, `routes_routers.py`, `routes_tasks.py`, and `scheduler/manager.py`. Remove all `import TaskManager` statements outside `tasks.py`.
- [x] 7.3 **Fix type hint regression**: In `routes_exclusions.py`, remove the unresolvable `task_manager: TaskManager` type annotation from `_make_progress_cb` to prevent `NameError` at module load time.

## 8. Build & Verify

- [x] 8.1 Rebuild Docker image and verify the stack starts without errors
- [ ] 8.2 Test end-to-end: trigger fetch cycle, verify SSE events stream with new granular messages, verify progress persists across route navigation and page reload, verify notification panel shows running tasks with progress bars, verify scheduled jobs create tracked tasks