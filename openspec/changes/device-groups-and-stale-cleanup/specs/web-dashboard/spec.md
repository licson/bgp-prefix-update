## ADDED Requirements

### Requirement: Device Groups Management Page
The system SHALL provide a Device Groups management page in the dashboard for creating, editing, and deleting device groups, and managing router memberships.

#### Scenario: View device groups list
- **WHEN** an admin navigates to the Device Groups page
- **THEN** the system SHALL display all device groups with name and description
- **AND** provide actions to edit or delete each group

#### Scenario: Create a device group
- **WHEN** an admin clicks "Add Group" and enters a name and description
- **THEN** the system SHALL create the group
- **AND** display it in the list

#### Scenario: Edit group router memberships
- **WHEN** an admin edits a device group
- **THEN** the system SHALL display a multi-select or dual-list of routers
- **AND** allow the admin to add or remove routers from the group

### Requirement: Router Detail Page
The system SHALL provide a Router Detail page at `/routers/:id` showing router metadata, group membership, prefix list counts, and operational actions.

#### Scenario: View router detail
- **WHEN** a user clicks a router on the Router Management page
- **THEN** the system SHALL navigate to `/routers/{id}`
- **AND** display the router's name, hostname, platform, port, dry-run status, last push result, and group memberships

#### Scenario: Edit router from detail page
- **WHEN** an operator edits the router's name or hostname
- **THEN** the system SHALL call `PUT /api/routers/{id}`
- **AND** update the displayed metadata

#### Scenario: View prefix list counts
- **WHEN** the router detail page loads
- **THEN** the system SHALL display the managed prefix list count
- **AND** the stale prefix list count from the last scan
- **AND** the last scan timestamp

#### Scenario: Trigger scan from detail page
- **WHEN** an operator clicks "Scan Device"
- **THEN** the system SHALL create a background task
- **AND** display progress via SSE
- **AND** refresh the counts when the task completes

#### Scenario: Preview stale removal from detail page
- **WHEN** an operator clicks "Remove Stale"
- **AND** there are stale prefix lists
- **THEN** the system SHALL display a preview dialog with the exact removal commands
- **AND** require confirmation

#### Scenario: Force push from detail page
- **WHEN** an operator clicks "Force Push"
- **AND** the router is not in dry-run mode
- **THEN** the system SHALL create a background task to push the full config with stale removal

### Requirement: ASN Deploy Target Selection
The system SHALL allow operators to configure deploy targets for an ASN during creation or editing, using a toggle for "all routers" and a dual-list picker for specific routers and groups.

#### Scenario: Create ASN with default targeting
- **WHEN** an operator creates an ASN and leaves "Deploy to all routers" enabled
- **THEN** the system SHALL create no deploy targets
- **AND** the ASN SHALL deploy to all routers

#### Scenario: Edit ASN with specific targets
- **WHEN** an operator disables "Deploy to all routers"
- **AND** selects router "pe01" and group "Edge-PEs" in the dual-list picker
- **THEN** the system SHALL store deploy targets for the ASN
- **AND** the ASN SHALL only deploy to "pe01" and routers in "Edge-PEs"

#### Scenario: View deploy targets on ASN list
- **WHEN** an operator views the ASN Management page
- **THEN** the system SHALL indicate whether an ASN has custom deploy targets
- **AND** optionally show a summary of targeted routers/groups
