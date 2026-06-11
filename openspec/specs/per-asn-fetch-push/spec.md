## Purpose

Allow operators to trigger individual ASN fetch and push cycles from the ASN detail page using background tasks.

## Requirements

### Requirement: Per-ASN Force Fetch
The system SHALL allow operators to trigger a fetch cycle for a single ASN from the ASN detail page, using the existing background task and SSE progress pattern.

#### Scenario: Trigger per-ASN fetch
- **WHEN** an operator clicks "Fetch Now" on an ASN detail page
- **THEN** the system SHALL create a background task with type `fetch_single`
- **AND** return HTTP 202 Accepted with the task ID
- **AND** the fetch cycle SHALL query IRR databases and RPKI for only that ASN
- **AND** run the merge, filter, and aggregate steps for the single ASN

#### Scenario: Per-ASN fetch shows progress
- **WHEN** a per-ASN fetch task is running
- **THEN** the ASN detail page SHALL display a progress indicator
- **AND** the notification panel SHALL show the running task with progress

#### Scenario: Duplicate per-ASN fetch prevention
- **WHEN** a per-ASN fetch is already running for the same ASN
- **AND** an operator clicks "Fetch Now" again
- **THEN** the system SHALL disable the button
- **AND** show a message that a fetch is already in progress

### Requirement: Per-ASN Force Push
The system SHALL allow operators to trigger a config push for a single ASN from the ASN detail page, generating and deploying prefix-list config for that ASN's prefixes only.

#### Scenario: Trigger per-ASN push
- **WHEN** an operator clicks "Push Now" on an ASN detail page
- **THEN** the system SHALL create a background task with type `push_single`
- **AND** return HTTP 202 Accepted with the task ID
- **AND** the push SHALL generate config for only that ASN's prefixes
- **AND** push the config to all non-dry-run routers

#### Scenario: Per-ASN push shows progress
- **WHEN** a per-ASN push task is running
- **THEN** the ASN detail page SHALL display a progress indicator
- **AND** the notification panel SHALL show the running task with progress
