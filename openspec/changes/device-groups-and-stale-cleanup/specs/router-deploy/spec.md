## MODIFIED Requirements

### Requirement: SSH Config Push via Scrapli Async
The system SHALL push generated prefix-list configs to routers via SSH using scrapli async, establishing concurrent SSH sessions to all target routers. The system SHALL filter ASNs per router based on deploy targets before generating config. The system SHALL discover stale prefix lists in the same SSH session and prepend removal commands to the config before loading.

#### Scenario: Push config to multiple routers concurrently with deploy targets
- **WHEN** a fetch and generate cycle completes
- **THEN** the system SHALL establish SSH connections to all non-dry-run routers concurrently
- **AND** for each router, SHALL include only ASNs that target that router directly or via a group the router belongs to
- **AND** SHALL discover existing prefix lists on the router via a show command
- **AND** SHALL generate removal commands for any stale prefix lists
- **AND** SHALL prepend the removal commands to the generated config
- **AND** SHALL load the combined config onto each router
- **AND** SHALL commit the config on each router

#### Scenario: One router push fails
- **WHEN** SSH push to router-3 fails with a connection timeout
- **THEN** the system SHALL continue pushing to remaining routers
- **AND** log the failure for router-3
- **AND** record the failure in the sync run metadata
- **AND** display a dashboard notification for the failed router

### Requirement: Force-Update Recovery
The system SHALL allow operators to trigger a force-update on a specific router to re-push the full config including stale prefix list removal, recovering from incomplete or failed pushes. The force-update SHALL execute as an async background task with real-time progress feedback.

#### Scenario: Force-update after failed push
- **WHEN** router-3 had a failed push in the last cycle
- **AND** an operator clicks "Force Update" for router-3 in the dashboard
- **THEN** the system SHALL create a background task and return a task ID immediately
- **AND** the system SHALL discover stale prefix lists on router-3
- **AND** the system SHALL re-push the full generated config with stale removal to router-3 in the background
- **AND** commit the config regardless of the previous failure state
- **AND** the dashboard SHALL display real-time progress via SSE

#### Scenario: Force-update progress feedback
- **WHEN** a force-update task is running for router-3
- **THEN** the dashboard SHALL display a progress bar
- **AND** show status messages like "Connecting to router..."
- **AND** update to "Complete" or "Failed" when the task finishes

## ADDED Requirements

### Requirement: Router Prefix List Scan Task
The system SHALL support a background task that SSHs to a router, discovers prefix lists, compares them with the expected managed set, and persists the results.

#### Scenario: Scan task discovers stale prefix lists
- **WHEN** a scan task runs for router "pe01"
- **THEN** the system SHALL SSH to the router and run the platform-specific show command
- **AND** parse the discovered prefix list names
- **AND** compute the expected names based on deploy targets
- **AND** identify stale names as the difference
- **AND** store managed count, stale count, stale names, and timestamp in the database

#### Scenario: Scan task fails due to SSH error
- **WHEN** a scan task cannot connect to the router
- **THEN** the system SHALL store the error message
- **AND** mark the task as failed
- **AND** display the error on the router detail page

### Requirement: Stale Prefix List Removal Task
The system SHALL support a standalone background task that removes all stale prefix lists from a router without pushing the full config.

#### Scenario: Remove stale prefix lists
- **WHEN** an operator triggers stale removal for router "pe01"
- **THEN** the system SHALL create a background task
- **AND** discover stale prefix lists
- **AND** generate removal commands
- **AND** push only the removal commands to the router
- **AND** update the scan record after completion
