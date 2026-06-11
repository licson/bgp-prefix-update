## MODIFIED Requirements

### Requirement: AS Detail Page
The system SHALL provide a dedicated AS Detail page at `/asns/:asnId` accessible from the dashboard, displaying ASN configuration, prefix status, paginated prefixes with natural sort, paginated history, and supporting inline configuration editing and per-ASN fetch/push actions.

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
- **AND** operators SHALL see an Edit button to switch to editable mode
- **AND** viewers SHALL see only read-only text with no Edit button

#### Scenario: View prefix status summary on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display the `last_updated` timestamp
- **AND** display RPKI breakdown counts (valid, invalid, not-found, rpki-only)
- **AND** display per-IRR-source prefix counts

#### Scenario: View paginated prefix list on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of current prefixes
- **AND** each row SHALL show prefix, origin ASN, IP version, RPKI status, IRR sources, and last seen timestamp
- **AND** the prefixes SHALL be sorted by IP version (IPv4 first), then by natural sort of the prefix in ascending order
- **AND** the table SHALL support pagination controls (next/previous/page numbers)
- **AND** the table SHALL fetch new pages from the server as the user navigates

#### Scenario: View paginated history on detail page
- **WHEN** a user views the AS Detail page
- **THEN** the system SHALL display a table of recent prefix changes
- **AND** each row SHALL show action (added/removed), prefix, origin ASN, IP version, IRR sources, RPKI status, and timestamp
- **AND** the table SHALL support server-side pagination

## ADDED Requirements for AS Detail Page

### Requirement: Per-ASN Action Buttons on Detail Page
The ASN detail page SHALL provide "Fetch Now" and "Push Now" buttons for operators to trigger per-ASN operations.

#### Scenario: Per-ASN fetch button
- **WHEN** an operator views the ASN detail page
- **THEN** the page SHALL display a "Fetch Now" button
- **AND** clicking the button SHALL trigger a single-ASN fetch cycle
- **AND** the button SHALL be disabled while a per-ASN fetch is running

#### Scenario: Per-ASN push button
- **WHEN** an operator views the ASN detail page
- **THEN** the page SHALL display a "Push Now" button
- **AND** clicking the button SHALL trigger a single-ASN config push
- **AND** the button SHALL be disabled while a per-ASN push is running