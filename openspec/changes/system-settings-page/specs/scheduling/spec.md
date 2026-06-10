## ADDED Requirements

### Requirement: Audit Log Retention Cleanup
The system SHALL provide an optional scheduled task to delete audit log entries older than the configured retention period.

#### Scenario: Retention cleanup runs on schedule
- **WHEN** the audit log retention cleanup job runs
- **AND** the configured retention is 90 days
- **THEN** the system SHALL delete all audit log entries with `created_at` older than 90 days

#### Scenario: Retention cleanup disabled
- **WHEN** the audit log retention is set to 0 or empty
- **THEN** the system SHALL NOT run the retention cleanup job
- **AND** all audit log entries SHALL be preserved