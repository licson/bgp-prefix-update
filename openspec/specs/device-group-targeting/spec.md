## Purpose

Manage device groups that aggregate routers and control ASN deploy targets for per-router config generation.

## Requirements

### Requirement: Device Groups for Routers
The system SHALL support device groups that aggregate routers. A router MAY belong to multiple groups. Groups SHALL have a unique name and optional description.

#### Scenario: Create a device group
- **WHEN** an operator creates a device group named "Edge-PEs" with description "Edge provider edge routers"
- **THEN** the system SHALL create the group in the database
- **AND** the group name SHALL be unique

#### Scenario: Add routers to a group
- **WHEN** an operator adds router "pe01" and router "pe02" to the "Edge-PEs" group
- **THEN** the system SHALL store the router-group memberships
- **AND** both routers SHALL be associated with the group

#### Scenario: Remove a router from a group
- **WHEN** an operator removes router "pe01" from the "Edge-PEs" group
- **THEN** the system SHALL delete the membership
- **AND** router "pe02" SHALL remain in the group

#### Scenario: Delete a device group
- **WHEN** an operator deletes the "Edge-PEs" group
- **THEN** the system SHALL delete the group and all its router memberships
- **AND** ASN deploy targets referencing the group SHALL be removed

### Requirement: ASN Deploy Targets
The system SHALL allow each ASN to have zero or more deploy targets. A target SHALL be either a specific router or a device group. An ASN with zero targets SHALL be deployed to all enabled routers.

#### Scenario: ASN with no targets deploys to all routers
- **WHEN** ASN 65530 has no deploy targets configured
- **THEN** the system SHALL include ASN 65530 in config generation for all enabled routers

#### Scenario: ASN targeted to a specific router
- **WHEN** ASN 65530 is configured with a deploy target of router "pe01"
- **THEN** the system SHALL include ASN 65530 only in config generation for "pe01"
- **AND** SHALL NOT include ASN 65530 for any other router

#### Scenario: ASN targeted to a device group
- **WHEN** ASN 65530 is configured with a deploy target of group "Edge-PEs"
- **AND** "Edge-PEs" contains routers "pe01" and "pe02"
- **THEN** the system SHALL include ASN 65530 in config generation for "pe01" and "pe02"
- **AND** SHALL NOT include ASN 65530 for router "core01" which is not in the group

#### Scenario: ASN targeted to multiple groups and routers
- **WHEN** ASN 65530 targets group "Edge-PEs" and router "core01"
- **THEN** the system SHALL deduplicate routers
- **AND** include ASN 65530 for "pe01", "pe02", and "core01"

#### Scenario: Clear all deploy targets from an ASN
- **WHEN** an operator removes all deploy targets from ASN 65530
- **THEN** the system SHALL delete all target rows for that ASN
- **AND** ASN 65530 SHALL revert to deploying to all routers

### Requirement: Config Generation Respects Deploy Targets
The system SHALL filter the ASN list per router based on deploy targets before generating config.

#### Scenario: Generate config for router with targeted ASNs
- **WHEN** generating config for router "pe01"
- **AND** ASN 65530 targets "pe01"
- **AND** ASN 65531 has no targets
- **AND** ASN 65532 targets "pe02" only
- **THEN** the generated config SHALL include prefix lists for ASN 65530 and ASN 65531
- **AND** SHALL NOT include prefix lists for ASN 65532
