## MODIFIED Requirements

### Requirement: ASN and AS-SET Management
The system SHALL allow operators to add, delete, and configure tracked ASNs and AS-SETs via the web dashboard. The ASN list SHALL support server-side pagination and keyword search.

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

#### Scenario: ASN list with pagination
- **WHEN** an operator views the ASN Management page with 200 ASNs
- **THEN** the system SHALL display the first 25 ASNs
- **AND** show pagination controls with a total count of 200
- **AND** fetch additional pages from the server as the user navigates

#### Scenario: Search ASNs by ASN number
- **WHEN** an operator types "645" in the ASN search field
- **THEN** the system SHALL send a search query to the backend
- **AND** display only ASNs whose ASN number or AS-SET name matches "645"

### Requirement: Server-Side Pagination for ASN List
The system SHALL support server-side pagination on the `GET /api/asns` endpoint using `limit`, `offset`, and `search` query parameters.

#### Scenario: Request ASN list with search
- **WHEN** an operator searches for "645" on the ASN Management page
- **THEN** the frontend SHALL send `GET /api/asns?limit=25&offset=0&search=645`
- **AND** the backend SHALL return ASNs matching the search term
- **AND** the response SHALL use the standard `{items, total, limit, offset}` envelope

#### Scenario: Clear search resets pagination
- **WHEN** an operator clears the search field
- **THEN** the frontend SHALL reset to page 1
- **AND** fetch the full ASN list without the search filter

### Requirement: Server-Side Pagination for Router List
The system SHALL support server-side pagination on the `GET /api/routers` endpoint using `limit` and `offset` query parameters.

#### Scenario: Request paginated router list
- **WHEN** an operator views the Router Management page
- **THEN** the frontend SHALL send `GET /api/routers?limit=25&offset=0`
- **AND** the backend SHALL return paginated router records
- **AND** the response SHALL use the standard `{items, total, limit, offset}` envelope

### Requirement: Server-Side Pagination for Vault List
The system SHALL support server-side pagination on the `GET /api/vault` endpoint using `limit` and `offset` query parameters.

#### Scenario: Request paginated vault list
- **WHEN** an admin views the Vault Credentials page
- **THEN** the frontend SHALL send `GET /api/vault?limit=25&offset=0`
- **AND** the backend SHALL return paginated vault entries
- **AND** the response SHALL use the standard `{items, total, limit, offset}` envelope

### Requirement: Server-Side Pagination for Audit Log List
The system SHALL support server-side pagination on the `GET /api/audit-logs` endpoint using `limit` and `offset` query parameters, composing with existing filter params (username, action, date range).

#### Scenario: Request paginated audit log with filters
- **WHEN** an admin filters audit logs by username "jane" and requests page 2
- **THEN** the frontend SHALL send `GET /api/audit-logs?username=jane&limit=25&offset=25`
- **AND** the backend SHALL return paginated, filtered audit log entries
- **AND** `total` SHALL reflect the count of entries matching the filters