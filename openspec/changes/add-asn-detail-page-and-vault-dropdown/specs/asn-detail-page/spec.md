## ADDED Requirements

### Requirement: ASN Status Aggregation Endpoint
The system SHALL expose a `GET /api/asns/{asn_id}/status` endpoint that returns aggregated RPKI status counts, IRR source counts, and the last successful fetch timestamp for a given ASN.

#### Scenario: View ASN status with active prefixes
- **WHEN** a user requests the status for ASN 64500
- **AND** the ASN has 89 valid, 62 not-found, and 5 RPKI-only prefixes
- **THEN** the endpoint SHALL return `rpki.valid=89`, `rpki.not_found=62`, and `rpki.rpki_only=5`
- **AND** the endpoint SHALL return the `completed_at` timestamp of the most recent successful fetch `sync_run` as `last_updated`

#### Scenario: View ASN status with invalid prefixes in last sync
- **WHEN** a user requests the status for ASN 64500
- **AND** the most recent fetch cycle dropped 3 prefixes due to RPKI Invalid
- **THEN** the endpoint SHALL return `rpki.invalid=3`
- **AND** the invalid count SHALL be derived from `prefix_history` entries where `action='dropped'` and `rpki_status='Invalid'` tied to the most recent fetch `sync_run`

#### Scenario: View ASN status with IRR source breakdown
- **WHEN** a user requests the status for ASN 64500
- **AND** the ASN has prefixes sourced from multiple IRR databases
- **THEN** the endpoint SHALL return an `irr_sources` object mapping each DB name to a count
- **AND** each prefix SHALL be counted for every source it appears in (overlapping counts)
- **AND** all 9 configured IRR databases SHALL be represented with a count of 0 if no prefixes were found

### Requirement: Server-Side Pagination for ASN Prefixes
The system SHALL support server-side pagination on the `GET /api/asns/{asn_id}/prefixes` endpoint using `limit` and `offset` query parameters.

#### Scenario: Request first page of prefixes
- **WHEN** a user requests `GET /api/asns/1/prefixes?limit=50&offset=0`
- **THEN** the endpoint SHALL return at most 50 prefix records
- **AND** the response SHALL be wrapped in an object with `items`, `total`, `limit`, and `offset`

#### Scenario: Request second page of prefixes
- **WHEN** a user requests `GET /api/asns/1/prefixes?limit=50&offset=50`
- **THEN** the endpoint SHALL return the next 50 prefix records starting from offset 50
- **AND** `total` SHALL reflect the full count of prefixes for the ASN

### Requirement: Pagination Metadata for ASN History
The system SHALL include pagination metadata in the `GET /api/asns/{asn_id}/history` endpoint response.

#### Scenario: Request prefix history with pagination
- **WHEN** a user requests `GET /api/asns/1/history?limit=100&offset=0`
- **THEN** the endpoint SHALL return a wrapped object with `items`, `total`, `limit`, and `offset`
- **AND** `total` SHALL reflect the full count of history entries for the ASN

### Requirement: AS Detail Page
The system SHALL provide a dedicated AS Detail page at `/asns/:asnId` accessible from the dashboard, displaying ASN configuration, prefix status, paginated prefixes, and paginated history.

#### Scenario: Navigate to AS Detail page
- **WHEN** a user clicks an ASN row on the ASN Management page
- **THEN** the system SHALL navigate to `/asns/{asn_id}`
- **AND** render the AS Detail page for that ASN

#### Scenario: View ASN overview on detail page
- **WHEN** a user views the AS Detail page for ASN 64500
- **THEN** the system SHALL display the ASN number, AS-SET, configured IRR sources, max prefix lengths (v4/v6), naming formats, and enabled status
- **AND** the overview card SHALL use a Grid layout without `spacing` negative margins that would cancel the Paper padding
- **AND** each Grid item SHALL have `py: 1` (8px vertical padding) to create breathing room between rows
- **AND** the Paper element SHALL NOT use `overflow: hidden` to mask layout issues

#### Scenario: View prefix status summary on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display the `last_updated` timestamp
- **AND** display RPKI breakdown counts (valid, invalid, not-found, rpki-only)
- **AND** display per-IRR-source prefix counts

#### Scenario: View paginated prefix list on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of current prefixes
- **AND** each row SHALL show prefix, origin ASN, IP version, RPKI status, IRR sources, and last seen timestamp
- **AND** the table SHALL support pagination controls (next/previous/page numbers)
- **AND** the table SHALL fetch new pages from the server as the user navigates

#### Scenario: View paginated history on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of recent prefix changes
- **AND** each row SHALL show action (added/removed), prefix, origin ASN, IP version, IRR sources, RPKI status, and timestamp
- **AND** the table SHALL support server-side pagination
