## MODIFIED Requirements

### Requirement: Dashboard Notification Panel
The system SHALL provide a notification panel accessible from all dashboard pages, showing running background tasks with live progress and recent notifications in reverse chronological order.

#### Scenario: View running tasks in notification panel
- **WHEN** an operator opens the notification panel
- **AND** there are running background tasks
- **THEN** the panel SHALL display a "Running Tasks" section above the notification history
- **AND** each running task SHALL show a task type label, a LinearProgress bar with percentage, and the current step message
- **AND** the notification panel SHALL NOT display completed or failed tasks in the running tasks section

#### Scenario: Notification panel hides running tasks section when idle
- **WHEN** no background tasks are running
- **THEN** the notification panel SHALL NOT display the "Running Tasks" section
- **AND** only show the notification history

#### Scenario: Bell badge shows active task count
- **WHEN** there are 2 running background tasks
- **THEN** the bell icon badge SHALL display "2"
- **AND** the badge SHALL update in real time as tasks start and complete

#### Scenario: View notification history
- **WHEN** an operator opens the notification panel
- **THEN** the system SHALL display recent notifications (last 50) below any running tasks section
- **AND** each notification SHALL include timestamp, type (info/warning/error), and message

### Requirement: Task-Aware UI for Long-Running Operations
The system SHALL provide a task-aware user interface that displays real-time progress for background tasks and prevents duplicate triggers. Task progress state SHALL persist across route navigation and be restored on page reload.

#### Scenario: Fetch cycle progress on Schedule page
- **WHEN** an operator clicks "Trigger Fetch Now"
- **THEN** the system SHALL disable the trigger button
- **AND** display a LinearProgress bar with percentage
- **AND** show status messages like "Fetching ASN 65530 (3/10)"
- **AND** enable the button again when the task completes

#### Scenario: Progress persists across route navigation
- **WHEN** a fetch cycle is running
- **AND** the operator navigates from the Schedule page to another route
- **THEN** the progress SHALL be preserved in a global Zustand store
- **AND** the notification panel SHALL continue to show the running task with current progress
- **WHEN** the operator navigates back to the Schedule page
- **THEN** the progress bar and message SHALL reflect the current state

#### Scenario: Progress restored after page reload with auth-aware rehydration
- **WHEN** a fetch cycle is running
- **AND** the operator reloads the page
- **THEN** if a JWT token exists, the system SHALL query `GET /api/tasks?status=running` to find active tasks
- **AND** re-subscribe to SSE streams for any running tasks
- **AND** display the current progress on the Schedule page
- **AND** if the token is not yet available (e.g., auth state not initialized), rehydration SHALL be deferred
- **AND** rehydration SHALL be re-triggered via `useAuthStore.subscribe()` when the token transitions from null to non-null (i.e., after login)

#### Scenario: Logout cleans up SSE connections
- **WHEN** the user logs out (token transitions from non-null to null)
- **THEN** the auth store subscription SHALL iterate all active `_eventSources`, close each EventSource connection, and delete the entries
- **AND** the system SHALL call `useTaskStore.setState({ activeTasks: {} })` to clear stale task state
- **AND** existing EventSource connections SHALL NOT remain open with an invalid token

#### Scenario: Force-update progress on Router Management page
- **WHEN** an operator clicks "Force Update" for a router
- **THEN** the system SHALL disable the Force Update button for that router
- **AND** display a progress indicator
- **AND** show a success snackbar when the push completes
- **AND** re-enable the button after completion or failure

#### Scenario: Duplicate trigger prevention in UI
- **WHEN** a fetch cycle is already running
- **THEN** the "Trigger Fetch Now" button SHALL be disabled
- **AND** the progress bar SHALL indicate the active task

#### Scenario: Recent tasks table on Schedule page
- **WHEN** an operator navigates to the Schedule page
- **THEN** the system SHALL display a table of recent background tasks
- **AND** each task SHALL show its type, status, progress, triggered by, and completion time
- **AND** the status SHALL be color-coded (green for succeeded, red for failed)

## ADDED Requirements

### Requirement: Global Zustand Task Store
The system SHALL use a global Zustand store (`useTaskStore`) to manage task progress state, rather than local component state. The store SHALL expose `subscribe(taskId, taskType)` to open EventSource connections and process SSE events, `unsubscribe(taskId)` to clean up connections, `removeTask(taskId)` to remove completed tasks after a delay, and `activeTasks` (a `Record<number, TaskProgress>`) to hold the current state of all active tasks.

#### Scenario: Subscribe creates EventSource connection
- **WHEN** `useTaskStore.getState().subscribe(taskId, taskType)` is called
- **THEN** the store SHALL add an entry to `activeTasks` with pending status
- **AND** open an EventSource connection to `/api/tasks/{taskId}/stream?token={token}`
- **AND** guard against duplicate subscriptions for the same taskId

#### Scenario: SSE event updates task state
- **WHEN** the EventSource receives a message
- **THEN** the store SHALL update the corresponding `activeTasks` entry with `progress`, `message`, `status`, and `step` from the event data
- **AND** if the status is "succeeded" or "failed", SHALL close the EventSource, enqueue a notification, and remove the task from `activeTasks` after a 2-second delay

#### Scenario: Unsubscribe closes connection
- **WHEN** `unsubscribe(taskId)` is called
- **THEN** the store SHALL close the EventSource for that taskId and remove it from `_eventSources`

### Requirement: Bogon Sync Progress Tracking
The system SHALL display real-time progress for bogon sync tasks via the notification panel and the Exclusions page.

#### Scenario: Bogon sync shows progress in notification panel
- **WHEN** an operator clicks "Sync Bogons Now"
- **THEN** the system SHALL subscribe to the bogon sync task's SSE stream
- **AND** display the running task with progress in the notification panel
- **AND** show a success snackbar when the sync completes

#### Scenario: Bogon sync progress shows download/clear/insert phases
- **WHEN** a bogon sync task is running
- **THEN** the notification panel SHALL display progress 5-20% during download with step "downloading"
- **AND** display progress 30% during clearing with step "clearing"
- **AND** display progress 40-95% during batch insert with step "inserting" and message "Inserted M/N prefixes"

### Requirement: Push Cycle Composite Progress
The system SHALL display a smooth progress bar for push cycles that spans both the preparation phase (connecting/generating per router) and the push phase (concurrent per-router push with per-completion callbacks).

#### Scenario: Push cycle progress spans entire operation
- **WHEN** a push cycle processes router 5 of 10 during preparation
- **THEN** the progress SHALL show `(5/20)*100 = 25%` using composite total `total_routers * 2`
- **WHEN** the push phase begins
- **THEN** the progress SHALL be at 50%
- **WHEN** 3 of 10 routers have been pushed
- **THEN** the progress SHALL show `(13/20)*100 = 65%`
- **AND** the message SHALL be "Pushed 3/10 routers" with step "pushing"

### Requirement: Deferred Import for Scheduler Bogon Sync
The system SHALL use deferred imports in the scheduler to avoid circular dependencies when reusing shared background runner functions.

#### Scenario: Scheduler imports _run_bogon_sync_bg lazily
- **WHEN** `SchedulerManager._bogon_sync_job` executes
- **THEN** it SHALL use `from irr_daemon.web.routes_exclusions import _run_bogon_sync_bg` inside the method body
- **AND** the deferred import SHALL prevent circular dependency errors at module load time