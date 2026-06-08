## ADDED Requirements

### Requirement: Configurable Cron-Based Scheduling
The system SHALL support configurable cron-based scheduling for fetch and deployment cycles, configurable via the web dashboard.

#### Scenario: Set fetch schedule
- **WHEN** an operator sets the fetch schedule to "every 6 hours" via the dashboard
- **THEN** the system SHALL run the full fetch pipeline (IRR + RPKI + merge + filter + aggregate + generate) every 6 hours

#### Scenario: Set deployment schedule
- **WHEN** an operator sets the deployment schedule to "every 12 hours"
- **THEN** the system SHALL push generated configs to all non-dry-run routers every 12 hours

#### Scenario: Custom cron expression
- **WHEN** an operator enters a cron expression "0 */4 * * *"
- **THEN** the system SHALL parse and validate the expression
- **AND** schedule the task accordingly

### Requirement: Manual Trigger
The system SHALL allow operators to manually trigger a fetch cycle or a deployment cycle via the dashboard, independent of the cron schedule.

#### Scenario: Manual fetch trigger
- **WHEN** an operator clicks "Fetch Now" in the dashboard
- **THEN** the system SHALL immediately start a fetch cycle
- **AND** update the dashboard with the progress and results

#### Scenario: Manual push trigger
- **WHEN** an operator clicks "Push Now" in the dashboard
- **THEN** the system SHALL immediately push generated configs to all non-dry-run routers

### Requirement: Schedule Visibility
The system SHALL display the current cron schedule configuration, next scheduled run time, and last run result in the dashboard.

#### Scenario: View schedule status
- **WHEN** an operator navigates to the schedule management page
- **THEN** the system SHALL display the configured cron expressions for fetch and push
- **AND** display the next scheduled run time for each
- **AND** display the last run timestamp and result (success/failure)
