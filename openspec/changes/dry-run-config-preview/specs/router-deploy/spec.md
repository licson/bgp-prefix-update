## MODIFIED Requirements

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