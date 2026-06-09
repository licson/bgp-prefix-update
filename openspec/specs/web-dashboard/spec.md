## Purpose

Provide a web-based management interface with multi-user RBAC, audit logging, prefix diff viewer, and in-app notifications.

## Requirements

### Requirement: Multi-User Authentication
The system SHALL support multi-user authentication with local user accounts stored in the database, using bcrypt-hashed passwords and JWT session tokens.

#### Scenario: User login
- **WHEN** a user submits valid username and password
- **THEN** the system SHALL verify the bcrypt hash
- **AND** issue a JWT token for the session
- **AND** log the login event in the audit log

#### Scenario: Invalid login attempt
- **WHEN** a user submits an incorrect password
- **THEN** the system SHALL reject the login attempt
- **AND** log the failed login event in the audit log

### Requirement: Role-Based Access Control
The system SHALL enforce RBAC with three roles: admin, operator, and viewer, each with defined permission levels.

#### Scenario: Admin role permissions
- **WHEN** a user has the admin role
- **THEN** the user SHALL have full access to manage users, vault, schedule, ASNs, routers, and exclusions

#### Scenario: Operator role permissions
- **WHEN** a user has the operator role
- **THEN** the user SHALL be able to manage ASNs, routers, trigger syncs, review diffs, toggle dry-run, and manage exclusions
- **AND** the user SHALL NOT be able to manage other users or modify system schedule

#### Scenario: Viewer role permissions
- **WHEN** a user has the viewer role
- **THEN** the user SHALL only be able to view prefixes, diffs, router status, and audit logs
- **AND** the user SHALL NOT be able to modify any configuration

#### Scenario: Unauthorized access attempt
- **WHEN** a viewer attempts to add a new ASN
- **THEN** the system SHALL return a 403 Forbidden error
- **AND** log the unauthorized access attempt in the audit log

### Requirement: Audit Logging
The system SHALL record an audit log entry for every user action including login, config change, router push, vault update, ASN add/delete, and role change.

#### Scenario: ASN added by operator
- **WHEN** operator "jane" adds ASN 65530 to the tracking list
- **THEN** the system SHALL record an audit log entry with timestamp, user "jane", action "add_asn", resource "65530", and role "operator"

#### Scenario: Router push triggered
- **WHEN** operator "jane" triggers a force-update for router-1
- **THEN** the system SHALL record an audit log entry with timestamp, user "jane", action "force_update", and resource "router-1"

### Requirement: Vault Credential Management
The system SHALL allow admins to manage router vault credentials via the dashboard, including creating credentials with a router selection dropdown and viewing credentials with router names.

#### Scenario: Open vault credential dialog
- **WHEN** an admin clicks "Add Credentials" on the Vault Credentials page
- **THEN** the system SHALL display a dropdown for router selection
- **AND** the dropdown SHALL list all routers by name with hostname in parentheses
- **AND** routers that already have a vault entry SHALL be excluded from the list

#### Scenario: Create vault credential via dropdown
- **WHEN** an admin selects a router from the dropdown and fills in username and password
- **THEN** the system SHALL submit the selected router's ID to the backend
- **AND** create the vault entry successfully

#### Scenario: View vault credentials list
- **WHEN** an admin views the Vault Credentials page
- **THEN** each row SHALL display the router's name
- **AND** the column header SHALL read "Router" instead of "Router ID"

### Requirement: ASN and AS-SET Management
The system SHALL allow operators to add, delete, and configure tracked ASNs and AS-SETs via the web dashboard.

#### Scenario: Add a new ASN
- **WHEN** an operator adds ASN 65530 with AS-SET "AS-EXAMPLE" via the dashboard
- **THEN** the system SHALL create a tracking entry for AS65530
- **AND** configure AS-EXAMPLE as the IRR object to query
- **AND** include it in the next fetch cycle

#### Scenario: Delete an ASN
- **WHEN** an operator removes ASN 65530 from the tracking list
- **THEN** the system SHALL remove the tracking entry
- **AND** remove associated prefix data
- **AND** exclude it from future fetch cycles

#### Scenario: Configure per-ASN settings
- **WHEN** an operator sets max-prefix-length-v4 to /20 for AS65530
- **THEN** the system SHALL update the ASN configuration
- **AND** apply the new limit in the next fetch cycle

### Requirement: AS Detail Page
The system SHALL provide a dedicated AS Detail page at `/asns/:asnId` accessible from the dashboard, displaying ASN configuration, prefix status, paginated prefixes, and paginated history.

#### Scenario: Navigate to AS Detail page
- **WHEN** a user clicks an ASN row on the ASN Management page
- **THEN** the system SHALL navigate to `/asns/{asn_id}`
- **AND** render the AS Detail page for that ASN

#### Scenario: View ASN overview on detail page
- **WHEN** a user views the AS Detail page for ASN 64500
- **THEN** the system SHALL display the ASN number, AS-SET, configured IRR sources, max prefix lengths (v4/v6), naming formats, and enabled status
- **AND** the overview card SHALL use a Grid layout without `spacing` negative margins that would cancel the Paper padding
- **AND** each Grid item SHALL have `py: 1` (8px vertical padding) to create breathing room between rows
- **AND** the Paper element SHALL NOT use `overflow: hidden` to mask layout issues

#### Scenario: View prefix status summary on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display the `last_updated` timestamp
- **AND** display RPKI breakdown counts (valid, invalid, not-found, rpki-only)
- **AND** display per-IRR-source prefix counts

#### Scenario: View paginated prefix list on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of current prefixes
- **AND** each row SHALL show prefix, origin ASN, IP version, RPKI status, IRR sources, and last seen timestamp
- **AND** the table SHALL support pagination controls (next/previous/page numbers)
- **AND** the table SHALL fetch new pages from the server as the user navigates

#### Scenario: View paginated history on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of recent prefix changes
- **AND** each row SHALL show action (added/removed), prefix, origin ASN, IP version, IRR sources, RPKI status, and timestamp
- **AND** the table SHALL support server-side pagination

### Requirement: ASN Status Aggregation Endpoint
The system SHALL expose a `GET /api/asns/{asn_id}/status` endpoint that returns aggregated RPKI status counts, IRR source counts, and the last successful fetch timestamp for a given ASN.

#### Scenario: View ASN status with active prefixes
- **WHEN** a user requests the status for ASN 64500
- **AND** the ASN has 89 valid, 62 not-found, and 5 RPKI-only prefixes
- **THEN** the endpoint SHALL return `rpki.valid=89`, `rpki.not_found=62`, and `rpki.rpki_only=5`
- **AND** the endpoint SHALL return the `completed_at` timestamp of the most recent successful fetch `sync_run` as `last_updated`

#### Scenario: View ASN status with invalid prefixes in last sync
- **WHEN** a user requests the status for ASN 64500
- **AND** the most recent fetch cycle dropped 3 prefixes due to RPKI Invalid
- **THEN** the endpoint SHALL return `rpki.invalid=3`
- **AND** the invalid count SHALL be derived from `prefix_history` entries where `action='dropped'` and `rpki_status='Invalid'` tied to the most recent fetch `sync_run`

#### Scenario: View ASN status with IRR source breakdown
- **WHEN** a user requests the status for ASN 64500
- **AND** the ASN has prefixes sourced from multiple IRR databases
- **THEN** the endpoint SHALL return an `irr_sources` object mapping each DB name to a count
- **AND** each prefix SHALL be counted for every source it appears in (overlapping counts)
- **AND** all 9 configured IRR databases SHALL be represented with a count of 0 if no prefixes were found

### Requirement: Server-Side Pagination for ASN Prefixes
The system SHALL support server-side pagination on the `GET /api/asns/{asn_id}/prefixes` endpoint using `limit` and `offset` query parameters.

#### Scenario: Request first page of prefixes
- **WHEN** a user requests `GET /api/asns/1/prefixes?limit=50&offset=0`
- **THEN** the endpoint SHALL return at most 50 prefix records
- **AND** the response SHALL be wrapped in an object with `items`, `total`, `limit`, and `offset`

#### Scenario: Request second page of prefixes
- **WHEN** a user requests `GET /api/asns/1/prefixes?limit=50&offset=50`
- **THEN** the endpoint SHALL return the next 50 prefix records starting from offset 50
- **AND** `total` SHALL reflect the full count of prefixes for the ASN

### Requirement: Pagination Metadata for ASN History
The system SHALL include pagination metadata in the `GET /api/asns/{asn_id}/history` endpoint response.

#### Scenario: Request prefix history with pagination
- **WHEN** a user requests `GET /api/asns/1/history?limit=100&offset=0`
- **THEN** the endpoint SHALL return a wrapped object with `items`, `total`, `limit`, and `offset`
- **AND** `total` SHALL reflect the full count of history entries for the ASN

### Requirement: Prefix Diff Viewer with Source Attribution
The system SHALL provide a prefix diff viewer in the dashboard showing prefix changes (additions and removals) between fetch cycles, with IRR source attribution per prefix.

#### Scenario: View prefix changes for an ASN
- **WHEN** an operator views the diff for AS65530 after a fetch cycle
- **THEN** the system SHALL display added prefixes, removed prefixes, and unchanged prefixes
- **AND** each prefix entry SHALL show its IRR source (e.g., "RADB, RIPE") or "RPKI"

#### Scenario: No changes detected
- **WHEN** an operator views the diff for AS65530 and no prefixes changed
- **THEN** the system SHALL display "No changes detected" for that ASN

### Requirement: Router Sync Status
The system SHALL display the sync status of each router in the dashboard, including last push time, push result, and current config state.

#### Scenario: Router successfully synced
- **WHEN** router-1's last push was successful at 2025-06-08T10:00:00Z
- **THEN** the dashboard SHALL display "Synced" status with the timestamp

#### Scenario: Router push failed
- **WHEN** router-3's last push failed with "SSH timeout"
- **THEN** the dashboard SHALL display "Failed" status with the error message and a "Force Update" button

### Requirement: Dry-Run Config Preview

The system SHALL allow operators to view the dry-run config output for routers with dry-run mode enabled, showing the generated config text without committing. The config output SHALL be rendered using virtualized DOM techniques to handle configs exceeding thousands of lines without browser performance degradation.

#### Scenario: View dry-run config text

- **WHEN** an operator views the dry-run preview for router-1
- **THEN** the system SHALL display the generated config text (not an SSH diff)
- **AND** indicate that the config has NOT been committed
- **AND** show the total number of lines in the output

#### Scenario: Dry-run preview with very long output

- **WHEN** the generated config is 10,000 lines long
- **THEN** the system SHALL render only the visible viewport lines using virtualization
- **AND** the browser SHALL maintain 60fps scrolling
- **AND** the "Copy to clipboard" operation SHALL copy the full 10,000 lines

### Requirement: Exclusion List Management
The system SHALL allow operators to add and remove entries from the custom exclusion list via the dashboard, in addition to the auto-synced bogon list.

#### Scenario: View exclusion list
- **WHEN** an operator navigates to the exclusion list management page
- **THEN** the system SHALL display all custom exclusion entries
- **AND** display the current bogon list status (last sync time, entry count)

#### Scenario: Add custom exclusion
- **WHEN** an operator adds 100.64.0.0/10 (CGNAT space) to the exclusion list
- **THEN** the system SHALL add the prefix to the custom exclusion list
- **AND** drop any matching prefixes in subsequent fetch cycles

### Requirement: React Single-Page Application Frontend
The system SHALL provide a React single-page application (SPA) as the web dashboard UI, served as static files by the FastAPI backend, communicating with the backend exclusively via the REST API.

#### Scenario: Initial page load
- **WHEN** a user navigates to the dashboard root URL
- **THEN** the system SHALL serve the React SPA's `index.html`
- **AND** the React app SHALL bootstrap and render the login page

#### Scenario: Client-side routing
- **WHEN** a user navigates to `/asns` or `/routers` within the SPA
- **THEN** the React router SHALL handle the route change without a full page reload
- **AND** FastAPI SHALL serve `index.html` for any non-`/api/*` route to support client-side routing

#### Scenario: API communication
- **WHEN** the React app needs to fetch or modify data
- **THEN** it SHALL make HTTP requests to `/api/*` endpoints with the JWT token in the `Authorization` header
- **AND** the React app SHALL NOT rely on server-rendered HTML for any dashboard content

### Requirement: In-App Notifications
The system SHALL display in-app notifications in the dashboard for prefix changes detected, router push results (success/failure), and system alerts (bogon sync failure, Routinator outage).

#### Scenario: Prefix change notification
- **WHEN** a fetch cycle detects 5 new prefixes and 2 removed prefixes across all ASNs
- **THEN** the dashboard SHALL display a notification summarizing the changes

#### Scenario: Router push failure notification
- **WHEN** a push cycle fails for router-3
- **THEN** the dashboard SHALL display a notification alerting the failure with the error message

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

### Requirement: Frontend Error Handling and Feedback
The system SHALL provide comprehensive error handling in the frontend UI, including global snackbar notifications for API errors, loading indicators for data fetching, error fallback UI for failed queries, and success confirmations for mutations.

#### Scenario: API error shows snackbar notification
- **WHEN** a query or mutation fails with a server error (e.g., 500 Internal Server Error)
- **THEN** the system SHALL display a snackbar notification with the error message
- **AND** the snackbar SHALL auto-dismiss after 5 seconds

#### Scenario: Loading state during data fetch
- **WHEN** a page is loading data from the API
- **THEN** the system SHALL display a loading spinner or skeleton placeholder
- **AND** the loading indicator SHALL disappear once data is loaded

#### Scenario: Query error fallback
- **WHEN** a page fails to load its primary data (e.g., database unreachable)
- **THEN** the system SHALL display an error alert with the failure reason
- **AND** provide a retry option where applicable

#### Scenario: Mutation success confirmation
- **WHEN** an operator successfully creates an ASN, router, or user
- **THEN** the system SHALL display a success snackbar confirming the action
- **AND** the confirmation SHALL include the type of object created

#### Scenario: Global error boundary catches render errors
- **WHEN** a React component throws an unexpected render error
- **THEN** the system SHALL display a friendly error fallback UI
- **AND** the error SHALL be logged to the console
- **AND** the user SHALL be able to retry by clicking a "Retry" button

### Requirement: Task-Aware UI for Long-Running Operations
The system SHALL provide a task-aware user interface on the Schedule and Router Management pages that displays real-time progress for background tasks (fetch cycles, push cycles, force-updates, bogon syncs) and prevents duplicate triggers. Task progress state SHALL persist across route navigation and be restored on page reload.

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
- **AND** if the token is not yet available, rehydration SHALL be deferred
- **AND** rehydration SHALL be re-triggered via `useAuthStore.subscribe()` when the token transitions from null to non-null (after login)

#### Scenario: Logout cleans up SSE connections
- **WHEN** the user logs out (token transitions from non-null to null)
- **THEN** the auth store subscription SHALL iterate all active EventSource connections, close each, and delete the entries
- **AND** the system SHALL clear stale task state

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
- **THEN** the store SHALL close the EventSource for that taskId and remove it from active connections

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

### Requirement: Audit Log Viewer
The system SHALL provide an audit log viewer in the dashboard with filtering by user, action type, and date range.

#### Scenario: Filter audit logs by user
- **WHEN** an operator filters the audit log by user "jane"
- **THEN** the system SHALL display only audit entries created by "jane"

#### Scenario: Filter audit logs by action type
- **WHEN** an admin filters the audit log by action type "vault_update"
- **THEN** the system SHALL display only vault-related audit entries