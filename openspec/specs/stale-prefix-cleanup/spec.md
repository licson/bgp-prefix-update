## Purpose

Discover, track, and remove stale prefix lists from routers by comparing live router state against expected managed prefixes.

## Requirements

### Requirement: Discover Prefix Lists from Routers
The system SHALL SSH to a router and run a platform-specific show command to discover all prefix lists matching the managed naming pattern. The discovery results SHALL be parsed to extract prefix list names.

#### Scenario: Discover prefix lists on Cisco IOS XR
- **WHEN** the system scans a Cisco IOS XR router
- **THEN** it SHALL execute `sh run | include prefix-set | include AS[0-9]+-PO | utility no-more`
- **AND** parse the output to extract names matching the pattern `AS\d+-PO(?:-v6)?`

#### Scenario: Discover prefix lists on Juniper JunOS
- **WHEN** the system scans a Juniper JunOS router
- **THEN** it SHALL execute `show configuration policy-options | grep policy-statement | match AS[0-9]+-PO | no-more`
- **AND** parse the output to extract names matching the pattern `AS\d+-PO(?:-v6)?`

#### Scenario: Discover prefix lists on Arista EOS
- **WHEN** the system scans an Arista EOS router
- **THEN** it SHALL execute `sh run | include (ip|ipv6) prefix-list AS[0-9]+-PO`
- **AND** parse the output to extract names matching the pattern `AS\d+-PO(?:-v6)?`

#### Scenario: Discovery handles routers with no matching prefix lists
- **WHEN** the system scans a router that has no prefix lists matching the pattern
- **THEN** it SHALL return an empty set of names
- **AND** SHALL NOT treat this as an error

### Requirement: Compute Expected Prefix List Names per Router
The system SHALL compute the set of expected prefix list names for a given router by taking all ASNs that target that router (via direct target or group membership) and generating both v4 and v6 names using each ASN's naming formats.

#### Scenario: Expected names for router with two targeted ASNs
- **WHEN** router "pe01" is targeted by ASN 65530 and ASN 65531
- **AND** both use default naming formats
- **THEN** the expected names SHALL be: `AS65530-PO`, `AS65530-PO-v6`, `AS65531-PO`, `AS65531-PO-v6`

### Requirement: Identify Stale Prefix Lists
The system SHALL compare discovered prefix list names against expected names. Any discovered name that is not in the expected set SHALL be considered stale.

#### Scenario: Router has stale prefix lists
- **WHEN** the router has prefix lists `AS65530-PO`, `AS65530-PO-v6`, `AS9999-PO`
- **AND** the expected set is `AS65530-PO`, `AS65530-PO-v6`
- **THEN** `AS9999-PO` SHALL be identified as stale

#### Scenario: Router has no stale prefix lists
- **WHEN** all discovered names are in the expected set
- **THEN** the stale count SHALL be zero

### Requirement: Generate Stale Removal Config
The system SHALL generate platform-specific configuration commands to remove stale prefix lists.

#### Scenario: Generate IOS XR stale removal
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the removal block SHALL contain:
  - `no prefix-set AS9999-PO`
  - `no prefix-set AS9999-PO-v6`

#### Scenario: Generate JunOS stale removal
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the removal block SHALL contain:
  - `delete policy-options policy-statement AS9999-PO`
  - `delete policy-options policy-statement AS9999-PO-v6`

#### Scenario: Generate EOS stale removal
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the removal block SHALL contain:
  - `no ip prefix-list AS9999-PO`
  - `no ipv6 prefix-list AS9999-PO-v6`

### Requirement: Persist Scan Results
The system SHALL store the last scan result for each router in the database to minimize repeated SSH connections.

#### Scenario: Store successful scan
- **WHEN** a scan completes successfully for router "pe01"
- **AND** managed count is 12 and stale count is 3
- **AND** stale names are `["AS9999-PO", "AS9999-PO-v6", "AS8888-PO"]`
- **THEN** the system SHALL upsert a row in `router_prefix_list_scans`
- **AND** the detail page SHALL display these counts without requiring a new SSH connection

#### Scenario: Store failed scan
- **WHEN** a scan fails due to SSH timeout
- **THEN** the system SHALL store the error message in `router_prefix_list_scans.error_message`
- **AND** the detail page SHALL display the error

### Requirement: Include Stale Removal in Every Push
The system SHALL automatically discover stale prefix lists and include removal commands in every config push (scheduled push, force update, and single-ASN push).

#### Scenario: Scheduled push includes stale removal
- **WHEN** a scheduled push cycle runs for router "pe01"
- **AND** the router has 2 stale prefix lists
- **THEN** the system SHALL discover stale lists in the same SSH session
- **AND** prepend removal commands to the generated config
- **AND** push the combined config

#### Scenario: Force update includes stale removal
- **WHEN** an operator triggers a force update for router "pe01"
- **THEN** the system SHALL include stale removal commands alongside the full config

### Requirement: Standalone Stale Removal Task
The system SHALL support a background task that removes stale prefix lists without pushing the full config.

#### Scenario: Operator triggers stale removal from router detail page
- **WHEN** an operator clicks "Remove Stale" on the router detail page
- **AND** confirms after previewing the removal commands
- **THEN** the system SHALL create a background task
- **AND** push only the stale removal commands to the router
