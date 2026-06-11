## Purpose

Schedule fetch and push cycles on configurable cron expressions, with manual trigger capability.

## Requirements

### Requirement: Configurable Cron-Based Scheduling
The system SHALL support configurable cron-based scheduling for fetch and deployment cycles, configurable via the web dashboard.

#### Scenario: Set fetch schedule
- **WHEN** an operator sets the fetch schedule to "every 6 hours" via the dashboard
- **THEN** the system SHALL run the full fetch pipeline (IRR + RPKI + merge + filter + aggregate + generate) every 6 hours

#### Scenario: Set deployment schedule
- **WHEN** an operator sets the deployment schedule to "every 12 hours"
- **THEN** the system SHALL push generated configs to all non-dry-run routers every 12 hours

#### Scenario: Custom cron expression
- **WHEN** an operator enters a cron expression "0 */4 * * *"
- **THEN** the system SHALL parse and validate the expression
- **AND** schedule the task accordingly

### Requirement: Timezone-Aware Scheduling
The system SHALL evaluate all cron expressions in the configured timezone, not the server's local timezone.

#### Scenario: Cron expressions fire in configured timezone
- **WHEN** the configured timezone is "Asia/Tokyo"
- **AND** a fetch schedule is set to "0 3 * * *" (3 AM)
- **THEN** the scheduler SHALL fire the fetch job at 3 AM Japan Standard Time (JST)
- **AND** the next run time displayed in the schedule list SHALL reflect JST

#### Scenario: Default timezone for scheduler
- **WHEN** no timezone has been explicitly configured
- **THEN** the scheduler SHALL default to UTC

#### Scenario: Daemon restart required after timezone change
- **WHEN** the timezone setting is changed
- **THEN** the running scheduler continues using the previous timezone
- **AND** the new timezone SHALL take effect after the daemon is restarted

### Requirement: Manual Trigger
The system SHALL allow operators to manually trigger a fetch cycle or a deployment cycle via the dashboard, independent of the cron schedule.

#### Scenario: Manual fetch trigger
- **WHEN** an operator clicks "Fetch Now" in the dashboard
- **THEN** the system SHALL immediately start a fetch cycle
- **AND** update the dashboard with the progress and results

#### Scenario: Manual push trigger
- **WHEN** an operator clicks "Push Now" in the dashboard
- **THEN** the system SHALL immediately push generated configs to all non-dry-run routers

### Requirement: Async Background Task Pattern
The system SHALL execute long-running operations (fetch cycle, push cycle, bogon sync, force-update) as asynchronous background tasks, returning a task ID immediately while the work continues in the background.

#### Scenario: Trigger fetch returns task ID immediately
- **WHEN** an operator triggers a fetch cycle via the API
- **THEN** the system SHALL return HTTP 202 Accepted with a task ID
- **AND** the fetch cycle SHALL run in a background task without blocking the HTTP response

#### Scenario: Query task status
- **WHEN** a client requests `GET /api/tasks/{task_id}`
- **THEN** the system SHALL return the task's current status (pending/running/succeeded/failed), progress percentage, message, and result/error

#### Scenario: Task completes successfully
- **WHEN** a background task completes without errors
- **THEN** the system SHALL update the task status to "succeeded"
- **AND** store the result payload in the task record
- **AND** set the completed_at timestamp

#### Scenario: Task fails with error
- **WHEN** a background task encounters an unhandled exception
- **THEN** the system SHALL catch the exception
- **AND** update the task status to "failed"
- **AND** store the error message in the task record
- **AND** set the completed_at timestamp

### Requirement: Real-Time Task Progress via SSE
The system SHALL provide a Server-Sent Events (SSE) endpoint for clients to receive real-time progress updates for background tasks, covering all task types including manually triggered and scheduler-triggered jobs.

#### Scenario: Subscribe to task progress stream
- **WHEN** a client opens an EventSource connection to `/api/tasks/{task_id}/stream?token={jwt}`
- **THEN** the system SHALL stream JSON events with the task's current status, progress, message, and optional step field
- **AND** deliver updates immediately when progress changes via event-driven push
- **AND** use JWT authentication via query parameter for SSE connections
- **AND** close the stream when the task reaches "succeeded" or "failed" status
- **AND** ensure proper cleanup by calling `task_manager.unsubscribe(task_id, queue)` in a `finally` block

#### Scenario: SSE shows ASN-level progress during fetch
- **WHEN** a fetch cycle is processing 10 ASNs and is currently on ASN 5
- **THEN** the SSE stream SHALL emit an event with progress=50 and message="Fetching ASN 65530 (5/10)"
- **AND** the step field SHALL indicate "fetching"

### Requirement: TaskManager Singleton Pattern
The system SHALL use a module-level singleton for `TaskManager` accessed via `get_task_manager(pool)`, replacing direct `TaskManager(pool)` construction throughout the codebase. This ensures all modules share the same subscriber registry and event bus.

#### Scenario: All modules use shared TaskManager
- **WHEN** any module needs a TaskManager (e.g., `routes_exclusions.py`, `routes_routers.py`, `scheduler/manager.py`)
- **THEN** it SHALL call `get_task_manager(pool)` instead of `TaskManager(pool)`
- **AND** the singleton SHALL be lazily created on first access and cached in a module-level `_task_manager_instance` variable

### Requirement: Duplicate Task Prevention
The system SHALL prevent duplicate concurrent execution of the same task type by checking for existing running or pending tasks before creating a new one.

#### Scenario: Block duplicate fetch trigger
- **WHEN** a fetch cycle is already running
- **AND** an operator attempts to trigger another fetch cycle
- **THEN** the system SHALL return HTTP 409 Conflict
- **AND** the response SHALL indicate that a fetch cycle is already running

#### Scenario: Allow new task after previous completion
- **WHEN** a fetch cycle has completed (status is "succeeded" or "failed")
- **AND** an operator triggers a new fetch cycle
- **THEN** the system SHALL allow the new task to be created

### Requirement: Task History and Listing
The system SHALL maintain a history of background tasks and provide an API to list recent tasks with filtering by task type and status.

#### Scenario: List recent tasks
- **WHEN** a client requests `GET /api/tasks`
- **THEN** the system SHALL return the most recent background tasks in reverse chronological order
- **AND** support optional filtering by `task_type` query parameter
- **AND** support optional filtering by `status` query parameter

#### Scenario: List running tasks
- **WHEN** a client requests `GET /api/tasks?status=running`
- **THEN** the system SHALL return only tasks with status "running"
- **AND** support combining with `task_type` filter (e.g., `?task_type=fetch&status=running`)

#### Scenario: View task details
- **WHEN** a client requests `GET /api/tasks/{task_id}`
- **THEN** the system SHALL return the full task record including status, progress, message, result, error, timestamps, and triggered_by

### Requirement: Stale Task Cleanup on Startup
The system SHALL mark any tasks still in "pending" or "running" status as failed when the daemon restarts, since the background tasks were terminated.

#### Scenario: Daemon restart with running tasks
- **WHEN** the daemon starts and finds tasks with status "running" or "pending" in the database
- **THEN** the system SHALL update their status to "failed"
- **AND** set the error message to "Daemon restarted before task completed"
- **AND** set the completed_at timestamp

### Requirement: Schedule Visibility
The system SHALL display the current cron schedule configuration, next scheduled run time, and last run result in the dashboard.

#### Scenario: View schedule status
- **WHEN** an operator navigates to the schedule management page
- **THEN** the system SHALL display the configured cron expressions for fetch and push
- **AND** display the next scheduled run time for each
- **AND** display the last run timestamp and result (success/failure)

### Requirement: Audit Log Retention Cleanup
The system SHALL provide an optional scheduled task to delete audit log entries older than the configured retention period.

#### Scenario: Retention cleanup runs on schedule
- **WHEN** the audit log retention cleanup job runs
- **AND** the configured retention is 90 days
- **THEN** the system SHALL delete all audit log entries with `created_at` older than 90 days

#### Scenario: Retention cleanup disabled
- **WHEN** the audit log retention is set to 0 or empty
- **THEN** the system SHALL NOT run the retention cleanup job
- **AND** all audit log entries SHALL be preserved