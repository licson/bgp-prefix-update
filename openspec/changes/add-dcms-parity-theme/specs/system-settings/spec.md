## MODIFIED Requirements

### Requirement: Configurable Settings
The system SHALL support the following configurable settings at minimum. The system SHALL NOT provide a server-side UI theme setting; theme preference is a client-side concern.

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

#### Scenario: No server-side UI theme setting
- **WHEN** an admin opens the System Settings page
- **THEN** the settings form SHALL NOT include a UI theme or appearance control
- **AND** the `/auth/bootstrap` response SHALL NOT include a `ui_theme` field
