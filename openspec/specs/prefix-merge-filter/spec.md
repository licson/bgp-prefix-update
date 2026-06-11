## Purpose

Deduplicate, filter, and aggregate prefix data from IRR and RPKI sources before config generation.

## Requirements

### Requirement: Prefix Deduplication by (prefix, origin_asn)
The system SHALL deduplicate prefixes across all IRR sources and RPKI using the composite key `(prefix, origin_asn)`.

#### Scenario: Same prefix and origin from multiple sources
- **WHEN** prefix 203.0.113.0/24 with origin AS65530 is found in RADB, RIPE, and RPKI
- **THEN** the system SHALL store a single prefix entry with all three source attributions

#### Scenario: Same prefix with different origins
- **WHEN** prefix 203.0.113.0/24 has origin AS65530 from RADB and origin AS65531 from RIPE
- **THEN** the system SHALL keep both entries as distinct prefixes (different origin_asn)

### Requirement: Team Cymru Bogon Filtering
The system SHALL daily synchronize bogon prefix lists from Team Cymru (`fullbogons-ipv4.txt` and `fullbogons-ipv6.txt`) and drop any prefix that matches a bogon entry.

#### Scenario: Daily bogon list sync
- **WHEN** the daily bogon sync runs
- **THEN** the system SHALL fetch `https://www.team-cymru.org/Services/Bogons/fullbogons-ipv4.txt`
- **AND** fetch `https://www.team-cymru.org/Services/Bogons/fullbogons-ipv6.txt`
- **AND** update the bogon prefix cache in the database

#### Scenario: Prefix matches a bogon
- **WHEN** prefix 192.168.0.0/16 is found in the IRR data for AS65530
- **AND** 192.168.0.0/16 is in the bogon list
- **THEN** the system SHALL drop the prefix
- **AND** record the drop reason as "bogon" in prefix history

#### Scenario: Bogon sync fails
- **WHEN** the Team Cymru HTTP request fails or times out
- **THEN** the system SHALL continue using the last cached bogon list
- **AND** log a warning that bogon sync failed
- **AND** display a dashboard notification

### Requirement: Max-Prefix-Length Enforcement
The system SHALL enforce configurable maximum prefix length limits per ASN, separately for IPv4 and IPv6. Prefixes more specific than the limit SHALL be dropped.

#### Scenario: IPv4 prefix exceeds max length
- **WHEN** AS65530 has max-prefix-length-v4 set to /24
- **AND** IRR contains 203.0.113.1/32 for AS65530
- **THEN** the system SHALL drop the /32 prefix
- **AND** record the drop reason as "exceeds max prefix length" in prefix history

#### Scenario: IPv6 prefix exceeds max length
- **WHEN** AS65530 has max-prefix-length-v6 set to /48
- **AND** IRR contains 2001:db8::/64 for AS65530
- **THEN** the system SHALL drop the /64 prefix

#### Scenario: Default max prefix lengths
- **WHEN** an ASN has no max-prefix-length configured
- **THEN** the system SHALL use default values of /24 for IPv4 and /48 for IPv6

### Requirement: Prefix Aggregation
The system SHALL aggregate prefixes in two phases: (1) remove overlapping prefixes, and (2) merge adjacent prefixes into their parent prefix.

#### Scenario: Overlapping prefix removal
- **WHEN** the prefix set contains both 203.0.113.0/24 and 203.0.113.0/20
- **THEN** the system SHALL remove 203.0.113.0/24 (it fits within /20)
- **AND** keep 203.0.113.0/20

#### Scenario: Adjacent prefix aggregation
- **WHEN** the prefix set contains both 203.0.113.0/24 and 203.0.113.1/24
- **THEN** the system SHALL merge them into 203.0.113.0/23

#### Scenario: Aggregation runs on ProcessPoolExecutor
- **WHEN** the aggregation phase executes
- **THEN** the system SHALL run the aggregation algorithm in a separate process via ProcessPoolExecutor
- **AND** the main asyncio event loop SHALL remain responsive to web dashboard requests

### Requirement: Configurable Exclusion List
The system SHALL support a user-managed exclusion list (in addition to bogons) for prefixes and ASNs that must not be registered.

#### Scenario: Add prefix to exclusion list via dashboard
- **WHEN** an operator adds 10.0.0.0/8 to the exclusion list via the dashboard
- **THEN** any IRR or RPKI prefix matching 10.0.0.0/8 SHALL be dropped in subsequent fetch cycles
- **AND** the exclusion SHALL appear in the exclusion list management view

#### Scenario: Remove prefix from exclusion list
- **WHEN** an operator removes 10.0.0.0/8 from the exclusion list via the dashboard
- **THEN** prefixes matching 10.0.0.0/8 SHALL no longer be dropped in subsequent fetch cycles

#### Scenario: Add ASN to exclusion list
- **WHEN** an operator adds ASN 64501 to the ASN exclusion list via the dashboard
- **THEN** any prefix with origin ASN 64501 SHALL be dropped in subsequent fetch cycles
- **AND** the exclusion SHALL appear in the ASN exclusion list management view

#### Scenario: Remove ASN from exclusion list
- **WHEN** an operator removes ASN 64501 from the ASN exclusion list via the dashboard
- **THEN** prefixes with origin ASN 64501 SHALL no longer be dropped in subsequent fetch cycles