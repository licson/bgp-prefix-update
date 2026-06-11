## Purpose

Persist and manage runtime system configuration settings via a database-backed key-value store and admin-only API.

## Requirements

### Requirement: System Settings Storage
The system SHALL persist runtime configuration settings in a `system_settings` database table with a key-value structure.

#### Scenario: Store a setting
- **WHEN** an admin sets the system display name to "BGP Prefix Manager"
- **THEN** the system SHALL store the key `display_name` with value "BGP Prefix Manager" in the `system_settings` table
- **AND** the value SHALL be immediately available for retrieval

#### Scenario: Update an existing setting
- **WHEN** an admin updates the audit log retention from 90 to 180 days
- **THEN** the system SHALL update the existing key's value
- **AND** update the `updated_at` timestamp

### Requirement: Settings API
The system SHALL expose `GET /api/settings` and `PUT /api/settings` endpoints for admins to read and update system settings.

#### Scenario: Read all settings
- **WHEN** an admin requests `GET /api/settings`
- **THEN** the system SHALL return all configured settings as key-value pairs
- **AND** include a `source` field for each indicating whether it came from DB or environment variable

#### Scenario: Update settings
- **WHEN** an admin sends `PUT /api/settings` with a payload of key-value pairs
- **THEN** the system SHALL update each provided key in the database
- **AND** log each setting change in the audit log

#### Scenario: Non-admin cannot access settings
- **WHEN** a non-admin user requests `GET /api/settings`
- **THEN** the system SHALL return 403 Forbidden

### Requirement: Configurable Settings
The system SHALL support the following configurable settings at minimum.

#### Scenario: Configure system display name
- **WHEN** an admin sets `display_name` to "My Network"
- **THEN** the system SHALL use "My Network" in the browser page title and dashboard header

#### Scenario: Configure audit log retention
- **WHEN** an admin sets `audit_log_retention_days` to 90
- **THEN** the system SHALL delete audit log entries older than 90 days during the retention cleanup job

#### Scenario: Configure timezone
- **WHEN** an admin sets `timezone` to "Asia/Tokyo"
- **THEN** the system SHALL store the timezone setting
- **AND** expose it via the `/auth/bootstrap` endpoint
- **AND** all timestamps displayed in the frontend SHALL be formatted in the configured timezone
- **AND** the scheduler SHALL evaluate cron expressions in the configured timezone

#### Scenario: Configure SMTP server (stored for future use)
- **WHEN** an admin sets SMTP host, port, username, and password
- **THEN** the system SHALL store the SMTP configuration
- **AND** NOT attempt to establish a connection or send emails

#### Scenario: Configure Routinator URL
- **WHEN** an admin sets `routinator_url` to "https://rpki.example.com"
- **THEN** the system SHALL use this URL for RPKI validation queries instead of the default

#### Scenario: Configure UI theme
- **WHEN** an admin sets `ui_theme` to "dark"
- **THEN** the system SHALL persist the setting
- **AND** the frontend SHALL apply the dark theme on next page load
- **WHEN** `ui_theme` is set to "auto"
- **THEN** the frontend SHALL follow the browser's `prefers-color-scheme` preference

### Requirement: System Settings Page
The system SHALL provide a System Settings page at `/settings` accessible only to admin users.

#### Scenario: View settings page
- **WHEN** an admin navigates to `/settings`
- **THEN** the system SHALL display a form with all configurable settings
- **AND** each setting SHALL have an appropriate input type (text, number, password, select)
- **AND** current values SHALL be pre-filled

#### Scenario: Save settings from page
- **WHEN** an admin modifies settings and clicks "Save"
- **THEN** the frontend SHALL send a PUT request with all changed values
- **AND** show a success snackbar on completion

#### Scenario: Non-admin cannot access settings page
- **WHEN** an operator navigates to `/settings`
- **THEN** the system SHALL redirect to the dashboard
- **AND** not display the settings page content

### Requirement: System Settings Page Grouping
The system SHALL display settings organized into labeled Paper groups on the System Settings page, arranged in a multi-column wrapping layout that uses available horizontal space.

#### Scenario: Settings page shows groups in multi-column layout
- **WHEN** an admin visits System Settings on a viewport wider than 720px
- **THEN** settings groups are arranged in a wrapping grid with multiple columns
- **AND** each group SHALL have a fixed width (no stretching to fill the container)
- **AND** groups SHALL wrap to new rows when horizontal space is insufficient
- **AND** each section SHALL have a heading and be wrapped in a separate Paper element
- **AND** the sections SHALL be: General, Appearance, Data Retention, SMTP, and Integrations

#### Scenario: Settings page stacks groups on narrow viewport
- **WHEN** an admin visits System Settings on a viewport narrower than 720px
- **THEN** all groups SHALL stack in a single vertical column
- **AND** each group SHALL take full width of the viewport

### Requirement: Timezone in Bootstrap
The system SHALL include the configured timezone in the `/auth/bootstrap` response so the frontend can use it for date formatting without an additional API call.

#### Scenario: Bootstrap returns timezone
- **WHEN** an authenticated admin requests `/auth/bootstrap`
- **THEN** the response SHALL include a `timezone` field with the configured timezone value
- **AND** the field SHALL default to `"UTC"` if no timezone has been configured
