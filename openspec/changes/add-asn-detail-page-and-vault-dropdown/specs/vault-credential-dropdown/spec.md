## ADDED Requirements

### Requirement: Router Selection Dropdown for Vault Credentials
The system SHALL provide a dropdown menu in the vault credential creation dialog that lists all routers, showing router name and hostname, and excludes routers that already have vault entries.

#### Scenario: Open vault credential dialog
- **WHEN** an admin clicks "Add Credentials" on the Vault Credentials page
- **THEN** the system SHALL display a dropdown for router selection
- **AND** the dropdown SHALL list all routers by name with hostname in parentheses
- **AND** routers that already have a vault entry SHALL be excluded from the list

#### Scenario: Create vault credential via dropdown
- **WHEN** an admin selects a router from the dropdown and fills in username and password
- **THEN** the system SHALL submit the selected router's ID to the backend
- **AND** create the vault entry successfully

### Requirement: Router Name Display in Vault List
The vault credentials list table SHALL display the router name instead of the raw router ID.

#### Scenario: View vault credentials list
- **WHEN** an admin views the Vault Credentials page
- **THEN** each row SHALL display the router's name
- **AND** the column header SHALL read "Router" instead of "Router ID"
