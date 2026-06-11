## Purpose

Define the server-side pagination pattern, consistent response envelope, and frontend pagination controls for all list endpoints.

## Requirements

### Requirement: Server-Side Pagination for List Endpoints
All list endpoints SHALL support server-side pagination via `limit` and `offset` query parameters with a default `limit` of 25.

#### Scenario: Request first page of records
- **WHEN** a user views a list page
- **THEN** the frontend SHALL send `limit=25&offset=0` to the backend
- **AND** the backend SHALL return at most 25 records
- **AND** the response SHALL be wrapped in an object with `items`, `total`, `limit`, and `offset`

#### Scenario: Request subsequent page
- **WHEN** a user clicks the next page button
- **THEN** the frontend SHALL increment the offset by the current page size
- **AND** the backend SHALL return the next page of records
- **AND** `total` SHALL reflect the full count of matching records

#### Scenario: Custom page size
- **WHEN** a user changes the page size selector to 50
- **THEN** the frontend SHALL send `limit=50&offset=0`
- **AND** the backend SHALL return at most 50 records

### Requirement: Consistent Wrapped Response Format
All paginated list endpoints SHALL return a consistent response envelope of `{items: [...], total: number, limit: number, offset: number}`.

#### Scenario: Empty result set
- **WHEN** a list endpoint returns zero matching records
- **THEN** the response SHALL contain `items: []`, `total: 0`, `limit: <requested limit>`, `offset: <requested offset>`

#### Scenario: Last page has fewer items than limit
- **WHEN** the last page of results has 7 items and the limit is 25
- **THEN** `items` SHALL contain 7 items
- **AND** `total` SHALL reflect the full count (e.g., 57)
- **AND** `limit` SHALL be 25

### Requirement: Frontend Pagination Controls
All list pages SHALL render MUI `TablePagination` component below the table with configurable page size options (10, 25, 50, 100).

#### Scenario: Pagination controls displayed
- **WHEN** a list page has more records than the current page size
- **THEN** the system SHALL display pagination controls at the bottom of the table
- **AND** the controls SHALL show the current page, total record count, and a page size selector

#### Scenario: Page size change resets to first page
- **WHEN** a user changes the page size from 25 to 50 while on page 3
- **THEN** the frontend SHALL reset to page 1 (offset 0)
- **AND** fetch records with the new page size
