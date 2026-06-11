## Purpose

Provide real-time progress streaming for background tasks via Server-Sent Events (SSE) with event-driven push, per-subscriber queue isolation, granular sub-step reporting, and structured task results.

## Requirements

### Requirement: Event-Driven SSE Streaming
The system SHALL stream task progress events using Server-Sent Events (SSE) with an event-driven push mechanism rather than database polling. Each task SHALL have an in-process queue that the SSE endpoint consumes from, yielding data immediately when progress updates occur.

#### Scenario: SSE delivers progress events instantly
- **WHEN** a background task emits a progress update
- **THEN** the SSE stream SHALL deliver the event to connected clients within 100ms
- **AND** the stream SHALL NOT poll the database at any interval

#### Scenario: SSE stream sends keepalive during idle periods
- **WHEN** a background task is running but no progress update occurs for 1 second
- **THEN** the SSE stream SHALL send a keepalive comment line to prevent connection timeout

#### Scenario: SSE endpoint creates per-subscriber queue
- **WHEN** a client opens an EventSource connection to `/api/tasks/{task_id}/stream`
- **THEN** the system SHALL create a dedicated `asyncio.Queue(maxsize=10)` for that client via `TaskManager.subscribe(task_id)`
- **AND** each concurrent client SHALL receive its own queue so events are not stolen between subscribers
- **AND** the queue SHALL be removed via `TaskManager.unsubscribe(task_id, queue)` when the client disconnects

#### Scenario: Race condition mitigation on SSE subscribe
- **WHEN** a client subscribes to a task's SSE stream
- **THEN** the endpoint SHALL re-read the task from the database after `subscribe()` completes
- **AND** if the task has already completed between the initial fetch and subscription, a synthetic terminal event SHALL be pushed into the subscriber's queue immediately
- **AND** if the task is still running, a synthetic running event SHALL be pushed so the client gets immediate feedback without waiting for the next progress update

### Requirement: SSE Event Format with Step Granularity
The SSE event payload SHALL be JSON with fields: `id` (int), `status` (string), `progress` (0-100 int), `message` (string), `step` (optional string), `result` (optional JSON), `error` (optional string). The `step` field SHALL indicate granular sub-steps where applicable.

#### Scenario: SSE event includes step field
- **WHEN** a push cycle emits progress for the "connecting" step
- **THEN** the SSE event SHALL include `"step": "connecting"` alongside `status`, `progress`, and `message`

### Requirement: TaskManager Singleton
The system SHALL maintain a single `TaskManager` instance shared across all modules, instead of each module creating its own instance. This ensures that queue subscriptions from the SSE endpoint and progress events from background runners reference the same subscriber registry.

#### Scenario: Shared singleton prevents event loss
- **WHEN** a background runner created by the scheduler calls `update_progress()`
- **AND** an SSE client subscribed via the HTTP endpoint
- **THEN** the progress event SHALL reach the subscriber because both sides use the same `TaskManager` instance via `get_task_manager(pool)`

### Requirement: Per-Subscriber Queue Isolation
The system SHALL maintain a list of queues per task ID (`dict[int, list[asyncio.Queue]]`), with each SSE subscriber receiving its own private queue. This prevents a single subscriber's disconnect from destroying events intended for other subscribers.

#### Scenario: Subscriber disconnect does not affect others
- **WHEN** subscriber A disconnects from a task's SSE stream
- **THEN** the system SHALL call `unsubscribe(task_id, queue_a)` which removes only queue A from the subscriber list
- **AND** subscriber B's queue SHALL remain intact and continue receiving events
- **AND** the event history SHALL NOT be truncated due to the disconnect

### Requirement: Granular Push Cycle Progress
The system SHALL emit progress events at each major sub-step of a push cycle: per-router connection, config generation, concurrent push execution (with per-completion reporting), and final result summary.

#### Scenario: Push cycle reports per-router steps
- **WHEN** a push cycle processes router-1 (1 of 5)
- **THEN** the SSE stream SHALL emit events with progress and messages such as `"Connecting to router-1 (1/5)"` with `step: "connecting"`
- **AND** subsequently `"Generating config for router-1 (1/5)"` with `step: "generating"`

#### Scenario: Push cycle reports concurrent push phase with per-router progress
- **WHEN** a push cycle begins pushing to all configured routers
- **THEN** the SSE stream SHALL emit an event with message `"Pushing to 5 routers..."` and `step: "pushing"`
- **AND** as each router push completes via `asyncio.as_completed`, the SSE stream SHALL emit events with messages such as `"Pushed 3/5 routers"`
- **AND** the progress SHALL use a composite total (`total_routers * 2`) so that the preparation phase occupies 0-50% and the push phase occupies 50-100%

#### Scenario: Push cycle reports result summary
- **WHEN** a push cycle completes
- **THEN** the SSE event SHALL include a message such as `"Push complete: 4 succeeded, 1 failed"`
- **AND** the `result` field SHALL contain a summary object with `routers_pushed`, `succeeded`, `failed`

### Requirement: Granular Fetch Cycle Progress
The system SHALL include ASN names in fetch cycle progress messages.

#### Scenario: Fetch cycle reports ASN name
- **WHEN** a fetch cycle processes ASN 65530 (3 of 10)
- **THEN** the SSE stream SHALL emit an event with message `"Fetching ASN 65530 (3/10)"` and `step: "fetching"`

### Requirement: Granular Bogon Sync Progress
The system SHALL emit progress events at each major phase of a bogon sync: downloading bogon lists, clearing existing data, and batch-inserting new prefixes.

#### Scenario: Bogon sync reports download phase
- **WHEN** a bogon sync task starts
- **THEN** the SSE stream SHALL emit an event with progress=5 and message `"Downloading bogon lists..."` with `step: "downloading"`
- **AND** when downloads complete, SHALL emit progress=20 with message `"Downloaded N bogon prefixes"`

#### Scenario: Bogon sync reports clearing phase
- **WHEN** a bogon sync clears existing data
- **THEN** the SSE stream SHALL emit an event with progress=30 and message `"Clearing existing bogon prefixes..."` with `step: "clearing"`

#### Scenario: Bogon sync reports insert phase with batch progress
- **WHEN** a bogon sync inserts prefixes into the database
- **THEN** the SSE stream SHALL emit an event with progress=40 and message `"Inserting N prefixes..."` with `step: "inserting"`
- **AND** inserts SHALL use `conn.executemany()` in batches of 500 rows for performance
- **AND** after each batch, the SSE stream SHALL emit an event with progress 40-95% (scaled by `inserted/total * 55`) and message `"Inserted M/N prefixes"`

#### Scenario: Bogon sync with zero prefixes
- **WHEN** a bogon sync downloads zero prefixes
- **THEN** the system SHALL skip the insert phase entirely
- **AND** emit progress=95 with message `"No prefixes to insert"`

### Requirement: Structured Task Results
The system SHALL include structured result summaries in task completion events, containing per-ASN statistics for fetch cycles and per-router results for push cycles.

#### Scenario: Fetch completion includes per-ASN stats
- **WHEN** a fetch cycle completes successfully
- **THEN** the SSE event SHALL include a `result` field with `asns_queried`, `total_prefixes`, `total_added`, `total_removed`

#### Scenario: Push completion includes per-router results
- **WHEN** a push cycle completes
- **THEN** the SSE event SHALL include a `result` field with `routers_pushed`, `succeeded`, `failed`, `errors`

### Requirement: Progress Callback Step Parameter
The system SHALL pass a `step` parameter through the progress callback chain to allow the frontend to display the current phase of a task.

#### Scenario: Progress callback accepts step
- **WHEN** a background function calls `progress_cb(current, total, message, step="inserting")`
- **THEN** the `_make_progress_cb` wrapper SHALL forward `step` to `task_manager.update_progress(task_id, pct, message, step=step)`
- **AND** the SSE event SHALL include the `step` field in the JSON payload

### Requirement: Failure Notifications for Background Tasks
Every background task runner SHALL create a database notification with type `error` when the task fails.

#### Scenario: Manual fetch cycle fails
- **WHEN** a manual fetch cycle task encounters an exception
- **THEN** a notification row is created with message containing "Fetch cycle failed" and the error details

#### Scenario: Scheduled push cycle fails
- **WHEN** a scheduled push cycle task encounters an exception
- **THEN** a notification row is created with message containing "Push cycle failed" and the error details

#### Scenario: Router force update fails
- **WHEN** a force update task for a specific router encounters an exception
- **THEN** a notification row is created with message containing the router identifier and failure reason

#### Scenario: Bogon sync fails
- **WHEN** a bogon sync task encounters an exception
- **THEN** a notification row is created with message containing "Bogon sync failed" and the error details

#### Scenario: Audit log cleanup fails
- **WHEN** an audit log cleanup task encounters an exception
- **THEN** a notification row is created with message containing "Audit log cleanup failed" and the error details

#### Scenario: Single ASN operation fails
- **WHEN** a single ASN fetch or push task encounters an exception
- **THEN** a notification row is created with message containing the ASN and failure reason

#### Scenario: Router scan or stale removal fails
- **WHEN** a router scan or stale prefix removal task encounters an exception
- **THEN** a notification row is created with message containing the router identifier and failure reason

### Requirement: Success Does Not Create Notifications
Background task runners SHALL NOT create notifications when a task completes successfully.

#### Scenario: Successful fetch cycle
- **WHEN** a fetch cycle completes without errors
- **THEN** no notification row is created for that task