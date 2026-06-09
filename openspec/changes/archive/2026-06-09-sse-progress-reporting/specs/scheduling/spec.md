## MODIFIED Requirements

### Requirement: Async Background Task Pattern
The system SHALL execute long-running operations (fetch cycle, push cycle, bogon sync, force-update) as asynchronous background tasks, returning a task ID immediately while the work continues in the background. This SHALL apply to both manually triggered and scheduler-triggered jobs.

#### Scenario: Trigger fetch returns task ID immediately
- **WHEN** an operator triggers a fetch cycle via the API
- **THEN** the system SHALL return HTTP 202 Accepted with a task ID
- **AND** the fetch cycle SHALL run in a background task without blocking the HTTP response

#### Scenario: Scheduled fetch creates background task
- **WHEN** a scheduled fetch cycle starts via cron
- **THEN** the system SHALL create a `background_tasks` row
- **AND** run the fetch cycle with the same progress callback mechanism as manual triggers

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
- **WHEN** `routes_exclusions.py` needs a TaskManager
- **THEN** it SHALL call `get_task_manager(pool)` instead of `TaskManager(pool)`
- **AND** the same applies to `routes_routers.py`, `routes_tasks.py`, and `scheduler/manager.py`
- **AND** the singleton SHALL be lazily created on first access and cached in a module-level `_task_manager_instance` variable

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