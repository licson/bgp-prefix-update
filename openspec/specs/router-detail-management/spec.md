## Purpose

Provide a dedicated router detail page with metadata, group membership, prefix list scan results, and operational actions.

## Requirements

### Requirement: Router Detail Page
The system SHALL provide a dedicated router detail page at `/routers/:id` accessible from the Router Management page, displaying router metadata, group membership, prefix list counts, and actions.

#### Scenario: Navigate to router detail page
- **WHEN** a user clicks a router row on the Router Management page
- **THEN** the system SHALL navigate to `/routers/{router_id}`
- **AND** render the Router Detail page

#### Scenario: View router metadata on detail page
- **WHEN** a user views the Router Detail page for router "pe01"
- **THEN** the system SHALL display the router's name, hostname, platform, port, dry-run status, and last push result

#### Scenario: Edit router name and hostname
- **WHEN** an operator edits the router's name or hostname on the detail page
- **AND** clicks Save
- **THEN** the system SHALL update the router record via `PUT /api/routers/{id}`
- **AND** display a success confirmation

### Requirement: Display Prefix List Counts
The system SHALL display managed and stale prefix list counts on the router detail page, loaded from the persisted scan record.

#### Scenario: View counts with recent scan
- **WHEN** the router has a scan record from 5 minutes ago
- **AND** managed count is 12 and stale count is 3
- **THEN** the detail page SHALL display these counts
- **AND** show the last scan timestamp

#### Scenario: View counts with no prior scan
- **WHEN** the router has never been scanned
- **THEN** the stale count SHALL display as "?" or "Not scanned"
- **AND** prompt the user to scan

### Requirement: Scan Device Action
The system SHALL provide a "Scan Device" button on the router detail page that triggers a background task to discover prefix lists from the router.

#### Scenario: Trigger scan from detail page
- **WHEN** an operator clicks "Scan Device"
- **THEN** the system SHALL create a background task
- **AND** display real-time progress
- **AND** update the counts on the page when the task completes

### Requirement: Stale Removal Preview Dialog
The system SHALL provide a preview dialog before removing stale prefix lists, showing the exact removal commands that will be sent.

#### Scenario: Preview stale removal
- **WHEN** an operator clicks "Remove Stale" on the detail page
- **AND** there are stale prefix lists
- **THEN** the system SHALL display a dialog with the platform-specific removal commands
- **AND** require confirmation before proceeding

#### Scenario: Preview with no stale prefix lists
- **WHEN** an operator clicks "Remove Stale"
- **AND** there are no stale prefix lists
- **THEN** the system SHALL display a message stating there is nothing to remove
- **AND** SHALL NOT create a background task

### Requirement: Force Push from Detail Page
The system SHALL provide a "Force Push" button on the router detail page that triggers a full config push including stale removal.

#### Scenario: Force push from detail page
- **WHEN** an operator clicks "Force Push"
- **AND** the router is not in dry-run mode
- **THEN** the system SHALL create a background task
- **AND** push the full config with stale removal
- **AND** display real-time progress

### Requirement: Config Preview from Detail Page
The system SHALL provide a "Preview Config" button on the router detail page that displays the generated config for that router.

#### Scenario: Preview config from detail page
- **WHEN** an operator clicks "Preview Config"
- **THEN** the system SHALL display the generated config text
- **AND** the preview SHALL NOT include stale removal commands (since discovery requires live SSH)
