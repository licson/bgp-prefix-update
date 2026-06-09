## Context

The current SSE implementation in `routes_tasks.py` polls the `background_tasks` database table every 1 second inside a `while True` loop. The `SchedulerManager` runs fetch/push/bogon-sync jobs without creating `background_tasks` rows, so they have no progress tracking. The frontend stores task progress (`activeTask`, `taskProgress`) as local `useState` in `Schedule.tsx` and `RouterManagement.tsx`, which disappears on route change or page reload. The `NotificationPanel` only shows persisted `notifications` table entries and ignores running tasks.

## Goals / Non-Goals

**Goals:**
- Replace DB-polling SSE with event-driven push using per-task in-process queues for zero-latency progress delivery
- Track all scheduled jobs (fetch, push, bogon-sync) as `background_tasks` rows with progress callbacks
- Add per-router granular progress steps during push cycle (connecting, generating config, per-completion push, result)
- Add ASN names to fetch cycle progress messages
- Show running tasks with live `LinearProgress` bars in the NotificationPanel (bell icon)
- Persist task progress across route navigation via global Zustand store; re-hydrate on page reload by re-fetching running tasks
- Add `status` query filter to `GET /api/tasks`

**Non-Goals:**
- No migration to WebSockets (SSE is sufficient for unidirectional server→client streaming)
- No database schema changes (existing `background_tasks` table is adequate)
- No breaking changes to the SSE event format or REST API
- No historical task visibility in NotificationPanel (only running tasks shown there)

## Decisions

### 1. Event Bus: Per-Subscriber asyncio.Queue List
Replace DB-polling with in-process `asyncio.Queue` instances. `TaskManager` maintains a `dict[int, list[asyncio.Queue]]` registry — each SSE subscriber gets its own queue to prevent event stealing between clients.

- On `update_progress`, `complete_task`, or `fail_task`, the manager pushes a payload to **all** subscriber queues for that task ID after the DB write.
- Queue maxsize is 10. On overflow, the oldest event is dropped (popped via `get_nowait`) before pushing the new event.
- The SSE endpoint consumes via `asyncio.wait_for(queue.get(), timeout=1.0)`, yielding immediately when data is available and falling back to a 1-second keepalive if the queue is empty.
- `subscribe(task_id)` creates a new queue, appends it to the subscriber list, and returns it.
- `unsubscribe(task_id, queue)` removes the specific queue from the subscriber list; if no more subscribers remain, cleans up the task key.

**Alternatives considered:** Redis pub/sub (overkill for single-process, adds infrastructure dependency), asyncio.Event (can't buffer multiple messages), polling with shorter interval (still wasteful).

### 2. TaskManager Singleton Pattern
All modules must share the same `TaskManager` instance so that SSE subscriptions and progress events reference the same subscriber registry. A module-level `_task_manager_instance` variable and `get_task_manager(pool)` factory function enforce this. Direct `TaskManager(pool)` construction is eliminated outside of `tasks.py`.

**Rationale:** The original code had each module creating its own `TaskManager(pool)` with a separate `_queues` dict. SSE events pushed from background runners (scheduler, HTTP background tasks) never reached the SSE client's queue because they wrote to a different instance's subscriber list. The singleton fixes this showstopper.

### 3. Race Condition Mitigation in SSE Endpoint
A race window exists between the initial `get_task(task_id)` call and the `subscribe()` call — the task could complete during that gap. The endpoint mitigates this by re-reading the task from DB after `subscribe()`:
- If the task is now completed, a synthetic terminal event is pushed into the subscriber's queue to close the stream.
- If the task is still running, a synthetic running event is pushed so the client gets immediate feedback without waiting for the next progress update.

### 4. SSE Event Format
Same top-level structure, backward-compatible. Add an optional `step` field for granular sub-steps:
```json
{"id": 42, "status": "running", "progress": 50, "message": "Pushing to router-3 (2/5)", "step": "pushing"}
```
The `step` field values are: `"connecting"`, `"generating"`, `"pushing"`, `"fetching"`, `"downloading"`, `"clearing"`, `"inserting"`, or omitted for generic progress.

### 5. Composite Progress for Push Cycle
Push cycle progress spans two sequential phases — preparation (connecting/generating per router) and push (concurrent per-router deploy). A single `progress_cb(current, total, message, step)` signature serves both phases using a **composite total**:

- `composite_total = total_routers * 2`
- **Preparation phase:** `progress_cb(idx, composite_total, ...)` → maps `idx` to 0-50%
- **Push phase:** `progress_cb(total_routers + pushed, composite_total, ...)` → maps `pushed` to 50-100%

The push phase replaces the single `deployer.push_to_routers()` call with individual `deployer.push_config()` calls launched concurrently via `asyncio.create_task()`. Results are collected with `asyncio.as_completed()`, emitting a progress event after each router push completes. Exception-safe wrapping catches task-level failures.

**Rationale for as_completed over gather:** `as_completed` yields results as they complete (not all at once), enabling per-router progress without sacrificing concurrency. Each push is still started immediately; only the result collection is incremental.

### 6. Bogon Sync Granular Progress with Batch Inserts
The bogon sync runner emits progress at each distinct phase:
- **5-20%:** Downloading bogon lists (step: `"downloading"`)
- **30%:** Clearing existing bogon prefixes (step: `"clearing"`)
- **40-95%:** Inserting new prefixes via `conn.executemany()` in batches of 500 rows (step: `"inserting"`)
- **100%:** via `complete_task` terminal event

The insert phase maps `inserted/total * 55` onto the 40-95% range, giving smooth per-batch progress. `executemany` replaces per-row inserts for performance (eliminates round-trips to PostgreSQL).

### 7. Global Task State Store (Zustand)
Create `web/src/store/tasks.ts`:
- `activeTasks: Record<number, TaskProgress>` where `TaskProgress = { id, type, progress, message, status, step? }`
- `subscribe(taskId, taskType)`: If no existing EventSource for this task, open one with JWT via query param, process events, update store, close stream on terminal status, enqueue notification, remove task after 2s delay
- `unsubscribe(taskId)`: Close EventSource
- Auth-aware rehydration via `useAuthStore.subscribe()` — re-fetches `GET /api/tasks?status=running` and re-subscribes on login; cleans up EventSources and clears state on logout

**Why not localStorage?** EventSource connections can't survive page reload. Re-fetching via API is simpler and always accurate. The auth subscription ensures rehydration works even if the token is not yet available at module load time.

### 8. NotificationPanel Running Tasks
The panel shows a "Running Tasks" section above the existing notifications list. Each running task renders a compact card with: task type label (e.g., "Fetch Cycle", "Push Cycle"), `LinearProgress` bar, and step message. The bell icon badge count reflects `activeTasks.size`. When no tasks are running, the section is hidden.

### 9. Scheduler Integration
`SchedulerManager._fetch_job`, `_push_job`, `_bogon_sync_job` create `background_tasks` rows via `TaskManager.create_task()`, wire progress callbacks, and call `complete_task`/`fail_task`. The `triggered_by` field is `"scheduler"`. Each job receives the singleton `TaskManager` via `get_task_manager(pool)`.

`_bogon_sync_job` reuses the shared `_run_bogon_sync_bg` function from `routes_exclusions.py` via a deferred import to avoid circular dependencies, instead of duplicating bogon sync logic internally.

### 10. Granular Push Progress
`run_push_cycle` emits progress callbacks at:
- Per-router: `"Connecting to {name} ({idx}/{total})"` → step: `"connecting"`
- Per-router after config: `"Generating config for {name} ({idx}/{total})"` → step: `"generating"`
- Per-router push completion: `"Pushed {pushed}/{total} routers"` → step: `"pushing"` (emitted for each router as `as_completed` returns)
- After all pushes: `"Push complete: {succeeded} succeeded, {failed} failed"` → step omitted

## Risks / Trade-offs

- **[Memory] In-process queues grow unbounded if no SSE client connects** → Mitigation: limit queue size to 10 per subscriber; on full, drop oldest before pushing new
- **[Staleness] Zustand store on page reload shows stale running tasks** → Mitigation: re-fetch `GET /api/tasks?status=running` on store init; auth-aware rehydration retries after login
- **[Concurrency] Scheduler jobs race with manual triggers** → Mitigation: `is_running()` check runs before task creation in both paths
- **[Complexity] NotificationPanel shows both running tasks and notifications** → Trade-off accepted: two sections with clear headers, running tasks section is compact
- **[Singleton] Pool mismatch on repeated `get_task_manager()` calls** → Mitigation: callers always pass the same pool object; no lock needed in single-threaded asyncio loop
- **[Logout] Stale EventSource connections after token invalidation** → Mitigation: auth store subscription closes all EventSources and clears task state on logout
- **[DRY] `_make_progress_cb` duplicated in routes_exclusions.py and routes_routers.py** → Accepted: small surface area, low drift risk. Could extract to `tasks.py` in future.