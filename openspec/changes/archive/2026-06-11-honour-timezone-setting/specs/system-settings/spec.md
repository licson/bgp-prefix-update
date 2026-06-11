## MODIFIED Requirements

### Requirement: Configurable Settings
The system SHALL support the following configurable settings at minimum.

#### Scenario: Configure timezone
- **WHEN** an admin sets `timezone` to "Asia/Tokyo"
- **THEN** the system SHALL store the timezone setting
- **AND** expose it via the `/auth/bootstrap` endpoint
- **AND** all timestamps displayed in the frontend SHALL be formatted in the configured timezone
- **AND** the scheduler SHALL evaluate cron expressions in the configured timezone

## ADDED Requirements

### Requirement: Timezone in Bootstrap
The system SHALL include the configured timezone in the `/auth/bootstrap` response so the frontend can use it for date formatting without an additional API call.

#### Scenario: Bootstrap returns timezone
- **WHEN** an authenticated admin requests `/auth/bootstrap`
- **THEN** the response SHALL include a `timezone` field with the configured timezone value
- **AND** the field SHALL default to `"UTC"` if no timezone has been configured