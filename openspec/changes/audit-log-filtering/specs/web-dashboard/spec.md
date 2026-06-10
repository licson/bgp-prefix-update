## MODIFIED Requirements

### Requirement: Audit Log Viewer
The system SHALL provide an audit log viewer in the dashboard with filtering by user (autocomplete), action type (dropdown), and date range.

#### Scenario: Filter audit logs by username autocomplete
- **WHEN** an operator types "ja" in the username filter field
- **THEN** the system SHALL display autocomplete suggestions matching "ja" (e.g., "jane", "jack")
- **WHEN** the operator selects "jane" from the suggestions
- **THEN** the system SHALL display only audit entries created by "jane"

#### Scenario: Filter audit logs by action dropdown
- **WHEN** an operator opens the action filter dropdown
- **THEN** the dropdown SHALL list all available action types (e.g., "login", "add_asn", "vault_update")
- **WHEN** the operator selects "vault_update"
- **THEN** the system SHALL display only vault-related audit entries

#### Scenario: Filter audit logs by date range
- **WHEN** an operator selects a start date of 2025-01-01 and an end date of 2025-01-31
- **THEN** the system SHALL display only audit entries created between those dates
- **AND** the date range SHALL be sent as `date_from` and `date_to` query params

#### Scenario: Combined filters
- **WHEN** an operator filters by username "jane", action "add_asn", and a date range
- **THEN** all three filters SHALL be applied together as AND conditions
- **AND** only matching audit entries SHALL be displayed

### Requirement: Audit Log Username Autocomplete API
The system SHALL provide an API endpoint for username autocomplete suggestions in the audit log filter.

#### Scenario: Request username suggestions
- **WHEN** an operator types in the username filter field
- **THEN** the frontend SHALL send a debounced request to an endpoint returning matching usernames
- **AND** the response SHALL be limited to 10 suggestions