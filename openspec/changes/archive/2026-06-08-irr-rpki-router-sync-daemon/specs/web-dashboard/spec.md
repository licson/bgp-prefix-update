## ADDED Requirements

### Requirement: Multi-User Authentication
The system SHALL support multi-user authentication with local user accounts stored in the database, using bcrypt-hashed passwords and JWT session tokens.

#### Scenario: User login
- **WHEN** a user submits valid username and password
- **THEN** the system SHALL verify the bcrypt hash
- **AND** issue a JWT token for the session
- **AND** log the login event in the audit log

#### Scenario: Invalid login attempt
- **WHEN** a user submits an incorrect password
- **THEN** the system SHALL reject the login attempt
- **AND** log the failed login event in the audit log

### Requirement: Role-Based Access Control
The system SHALL enforce RBAC with three roles: admin, operator, and viewer, each with defined permission levels.

#### Scenario: Admin role permissions
- **WHEN** a user has the admin role
- **THEN** the user SHALL have full access to manage users, vault, schedule, ASNs, routers, and exclusions

#### Scenario: Operator role permissions
- **WHEN** a user has the operator role
- **THEN** the user SHALL be able to manage ASNs, routers, trigger syncs, review diffs, toggle dry-run, and manage exclusions
- **AND** the user SHALL NOT be able to manage other users or modify system schedule

#### Scenario: Viewer role permissions
- **WHEN** a user has the viewer role
- **THEN** the user SHALL only be able to view prefixes, diffs, router status, and audit logs
- **AND** the user SHALL NOT be able to modify any configuration

#### Scenario: Unauthorized access attempt
- **WHEN** a viewer attempts to add a new ASN
- **THEN** the system SHALL return a 403 Forbidden error
- **AND** log the unauthorized access attempt in the audit log

### Requirement: Audit Logging
The system SHALL record an audit log entry for every user action including login, config change, router push, vault update, ASN add/delete, and role change.

#### Scenario: ASN added by operator
- **WHEN** operator "jane" adds ASN 65530 to the tracking list
- **THEN** the system SHALL record an audit log entry with timestamp, user "jane", action "add_asn", resource "65530", and role "operator"

#### Scenario: Router push triggered
- **WHEN** operator "jane" triggers a force-update for router-1
- **THEN** the system SHALL record an audit log entry with timestamp, user "jane", action "force_update", and resource "router-1"

### Requirement: ASN and AS-SET Management
The system SHALL allow operators to add, delete, and configure tracked ASNs and AS-SETs via the web dashboard.

#### Scenario: Add a new ASN
- **WHEN** an operator adds ASN 65530 with AS-SET "AS-EXAMPLE" via the dashboard
- **THEN** the system SHALL create a tracking entry for AS65530
- **AND** configure AS-EXAMPLE as the IRR object to query
- **AND** include it in the next fetch cycle

#### Scenario: Delete an ASN
- **WHEN** an operator removes ASN 65530 from the tracking list
- **THEN** the system SHALL remove the tracking entry
- **AND** remove associated prefix data
- **AND** exclude it from future fetch cycles

#### Scenario: Configure per-ASN settings
- **WHEN** an operator sets max-prefix-length-v4 to /20 for AS65530
- **THEN** the system SHALL update the ASN configuration
- **AND** apply the new limit in the next fetch cycle

### Requirement: Prefix Diff Viewer with Source Attribution
The system SHALL provide a prefix diff viewer in the dashboard showing prefix changes (additions and removals) between fetch cycles, with IRR source attribution per prefix.

#### Scenario: View prefix changes for an ASN
- **WHEN** an operator views the diff for AS65530 after a fetch cycle
- **THEN** the system SHALL display added prefixes, removed prefixes, and unchanged prefixes
- **AND** each prefix entry SHALL show its IRR source (e.g., "RADB, RIPE") or "RPKI"

#### Scenario: No changes detected
- **WHEN** an operator views the diff for AS65530 and no prefixes changed
- **THEN** the system SHALL display "No changes detected" for that ASN

### Requirement: Router Sync Status
The system SHALL display the sync status of each router in the dashboard, including last push time, push result, and current config state.

#### Scenario: Router successfully synced
- **WHEN** router-1's last push was successful at 2025-06-08T10:00:00Z
- **THEN** the dashboard SHALL display "Synced" status with the timestamp

#### Scenario: Router push failed
- **WHEN** router-3's last push failed with "SSH timeout"
- **THEN** the dashboard SHALL display "Failed" status with the error message and a "Force Update" button

### Requirement: Dry-Run Config Preview
The system SHALL allow operators to view the dry-run config output for routers with dry-run mode enabled, showing the diff of what would change without committing.

#### Scenario: View dry-run diff
- **WHEN** an operator views the dry-run preview for router-1
- **THEN** the system SHALL display the config diff (lines to be added/removed)
- **AND** indicate that the config has NOT been committed

### Requirement: Exclusion List Management
The system SHALL allow operators to add and remove entries from the custom exclusion list via the dashboard, in addition to the auto-synced bogon list.

#### Scenario: View exclusion list
- **WHEN** an operator navigates to the exclusion list management page
- **THEN** the system SHALL display all custom exclusion entries
- **AND** display the current bogon list status (last sync time, entry count)

#### Scenario: Add custom exclusion
- **WHEN** an operator adds 100.64.0.0/10 (CGNAT space) to the exclusion list
- **THEN** the system SHALL add the prefix to the custom exclusion list
- **AND** drop any matching prefixes in subsequent fetch cycles

### Requirement: React Single-Page Application Frontend
The system SHALL provide a React single-page application (SPA) as the web dashboard UI, served as static files by the FastAPI backend, communicating with the backend exclusively via the REST API.

#### Scenario: Initial page load
- **WHEN** a user navigates to the dashboard root URL
- **THEN** the system SHALL serve the React SPA's `index.html`
- **AND** the React app SHALL bootstrap and render the login page

#### Scenario: Client-side routing
- **WHEN** a user navigates to `/asns` or `/routers` within the SPA
- **THEN** the React router SHALL handle the route change without a full page reload
- **AND** FastAPI SHALL serve `index.html` for any non-`/api/*` route to support client-side routing

#### Scenario: API communication
- **WHEN** the React app needs to fetch or modify data
- **THEN** it SHALL make HTTP requests to `/api/*` endpoints with the JWT token in the `Authorization` header
- **AND** the React app SHALL NOT rely on server-rendered HTML for any dashboard content

### Requirement: In-App Notifications
The system SHALL display in-app notifications in the dashboard for prefix changes detected, router push results (success/failure), and system alerts (bogon sync failure, Routinator outage).

#### Scenario: Prefix change notification
- **WHEN** a fetch cycle detects 5 new prefixes and 2 removed prefixes across all ASNs
- **THEN** the dashboard SHALL display a notification summarizing the changes

#### Scenario: Router push failure notification
- **WHEN** a push cycle fails for router-3
- **THEN** the dashboard SHALL display a notification alerting the failure with the error message

### Requirement: Dashboard Notification Panel
The system SHALL provide a notification panel accessible from all dashboard pages, showing recent notifications in reverse chronological order.

#### Scenario: View notification history
- **WHEN** an operator opens the notification panel
- **THEN** the system SHALL display recent notifications (last 50)
- **AND** each notification SHALL include timestamp, type (info/warning/error), and message

### Requirement: Audit Log Viewer
The system SHALL provide an audit log viewer in the dashboard with filtering by user, action type, and date range.

#### Scenario: Filter audit logs by user
- **WHEN** an operator filters the audit log by user "jane"
- **THEN** the system SHALL display only audit entries created by "jane"

#### Scenario: Filter audit logs by action type
- **WHEN** an admin filters the audit log by action type "vault_update"
- **THEN** the system SHALL display only vault-related audit entries
