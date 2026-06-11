## Purpose

Push generated prefix-list configs to target routers via async SSH, with dry-run mode, force-update recovery, and encrypted credential vault.

## Requirements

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

### Requirement: Per-Router Dry-Run Mode

The system SHALL support a per-router dry-run toggle. When enabled, the system SHALL NOT establish any SSH connection to the router; instead, it SHALL return the generated config text as a preview, allowing operators to review what would be pushed.

#### Scenario: Dry-run mode enabled on a router

- **WHEN** router-1 has dry-run mode set to true
- **THEN** the system SHALL NOT establish any SSH connection to router-1
- **AND** the system SHALL return the generated config text directly as the "diff"
- **AND** the system SHALL NOT require vault credentials for dry-run routers
- **AND** the dashboard SHALL display a "Preview Config" action instead of "Force Update"

#### Scenario: Toggle dry-run mode off

- **WHEN** an operator disables dry-run mode on router-1
- **THEN** subsequent push cycles SHALL establish SSH connections to router-1
- **AND** load and commit the generated config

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

### Requirement: Encrypted Credential Vault
The system SHALL store router SSH credentials (username, password/key) encrypted in the PostgreSQL database. The encryption key SHALL be derived from a master secret provided via environment variable or Docker secret.

#### Scenario: Store router credentials
- **WHEN** an operator adds SSH credentials for router-1 via the dashboard vault management
- **THEN** the system SHALL encrypt the credentials using the vault master key
- **AND** store the encrypted blob in the vault_entries table
- **AND** the plaintext credentials SHALL NOT be stored anywhere

#### Scenario: Retrieve credentials for SSH push
- **WHEN** the system needs to establish an SSH connection to router-1
- **THEN** the system SHALL decrypt the credentials from the vault using the master key
- **AND** use the decrypted credentials for the SSH session
- **AND** discard the plaintext credentials from memory after the session

### Requirement: Vault Management via Web UI
The system SHALL provide a vault management interface in the web dashboard for CRUD operations on router credentials.

#### Scenario: Add new router credentials
- **WHEN** an operator adds a new router with SSH credentials via the dashboard
- **THEN** the system SHALL create a new encrypted vault entry
- **AND** log the vault creation in the audit log

#### Scenario: Update router credentials
- **WHEN** an operator updates the SSH credentials for an existing router
- **THEN** the system SHALL re-encrypt and update the vault entry
- **AND** log the vault update in the audit log

#### Scenario: Delete router credentials
- **WHEN** an operator deletes a router from the dashboard
- **THEN** the system SHALL remove the corresponding vault entry
- **AND** log the vault deletion in the audit log

### Requirement: Push Result Logging
The system SHALL log the result (success/failure) of every router push attempt with timestamp, router identifier, and error details if applicable.

#### Scenario: Successful push
- **WHEN** config push to router-1 succeeds
- **THEN** the system SHALL record a success entry with timestamp, router-1 identifier, and sync run ID

#### Scenario: Failed push with error details
- **WHEN** config push to router-3 fails with "SSH authentication failed"
- **THEN** the system SHALL record a failure entry with timestamp, router-3 identifier, sync run ID, and the error message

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