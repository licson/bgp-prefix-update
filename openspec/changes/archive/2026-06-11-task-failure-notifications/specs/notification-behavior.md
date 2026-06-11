## ADDED Requirements

### Requirement: All background task failures create notifications
Every background task runner SHALL create a database notification with type `error` when the task fails.

#### Scenario: Manual fetch cycle fails
- **WHEN** a manual fetch cycle task encounters an exception
- **THEN** a notification row is created with message containing "Fetch cycle failed" and the error details

#### Scenario: Scheduled push cycle fails
- **WHEN** a scheduled push cycle task encounters an exception
- **THEN** a notification row is created with message containing "Push cycle failed" and the error details

#### Scenario: Router force update fails
- **WHEN** a force update task for a specific router encounters an exception
- **THEN** a notification row is created with message containing the router identifier and failure reason

#### Scenario: Bogon sync fails
- **WHEN** a bogon sync task encounters an exception
- **THEN** a notification row is created with message containing "Bogon sync failed" and the error details

#### Scenario: Audit log cleanup fails
- **WHEN** an audit log cleanup task encounters an exception
- **THEN** a notification row is created with message containing "Audit log cleanup failed" and the error details

#### Scenario: Single ASN fetch fails
- **WHEN** a single ASN fetch task encounters an exception
- **THEN** a notification row is created with message containing the ASN and failure reason

#### Scenario: Single ASN push fails
- **WHEN** a single ASN push task encounters an exception
- **THEN** a notification row is created with message containing the ASN and failure reason

#### Scenario: Router scan fails
- **WHEN** a router scan task encounters an exception
- **THEN** a notification row is created with message containing the router identifier and failure reason

#### Scenario: Stale prefix removal fails
- **WHEN** a stale prefix removal task encounters an exception
- **THEN** a notification row is created with message containing the router identifier and failure reason

### Requirement: Success does not create notifications
Background task runners SHALL NOT create notifications when a task completes successfully.

#### Scenario: Successful fetch cycle
- **WHEN** a fetch cycle completes without errors
- **THEN** no notification row is created for that task
