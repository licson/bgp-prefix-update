## ADDED Requirements

### Requirement: System Settings Page in Navigation
The dashboard SHALL provide a System Settings page accessible from the navigation sidebar for admin users.

#### Scenario: Settings nav item visible to admins
- **WHEN** a user with admin role views the sidebar navigation
- **THEN** the system SHALL display a "Settings" link with a gear icon
- **WHEN** a user with operator or viewer role views the sidebar navigation
- **THEN** the system SHALL NOT display the "Settings" link

#### Scenario: Navigate to settings page
- **WHEN** an admin clicks the "Settings" nav item
- **THEN** the system SHALL navigate to `/settings`
- **AND** render the System Settings page

### Requirement: Admin-Only Settings Access
The system SHALL enforce that only admin users can access the System Settings page and API.

#### Scenario: Operator redirected from settings
- **WHEN** an operator types `/settings` in the browser address bar
- **THEN** the system SHALL redirect them to the dashboard home page
- **AND** not render the settings page content