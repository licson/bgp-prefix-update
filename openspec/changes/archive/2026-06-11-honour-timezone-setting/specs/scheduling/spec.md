## ADDED Requirements

### Requirement: Timezone-Aware Scheduling
The system SHALL evaluate all cron expressions in the configured timezone, not the server's local timezone.

#### Scenario: Cron expressions fire in configured timezone
- **WHEN** the configured timezone is "Asia/Tokyo"
- **AND** a fetch schedule is set to "0 3 * * *" (3 AM)
- **THEN** the scheduler SHALL fire the fetch job at 3 AM Japan Standard Time (JST)
- **AND** the next run time displayed in the schedule list SHALL reflect JST

#### Scenario: Default timezone for scheduler
- **WHEN** no timezone has been explicitly configured
- **THEN** the scheduler SHALL default to UTC

#### Scenario: Daemon restart required after timezone change
- **WHEN** the timezone setting is changed
- **THEN** the running scheduler continues using the previous timezone
- **AND** the new timezone SHALL take effect after the daemon is restarted