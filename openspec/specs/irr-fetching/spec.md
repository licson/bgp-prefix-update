## Purpose

Query all 9 major IRR databases concurrently using the IRRd native protocol, with recursive AS-SET expansion and per-prefix source attribution.

## Requirements

### Requirement: Multi-DB IRR Whois Queries
The system SHALL concurrently query all 9 configured IRR databases (RADB, APNIC, RIPE, ARIN, LACNIC, AfriNIC, LEVEL3, NTTCOM, ALTDB) for each tracked ASN/AS-SET using the IRRd native protocol over TCP.

#### Scenario: Successful concurrent query to all DBs
- **WHEN** a fetch cycle runs for ASN 65530
- **THEN** the system establishes TCP connections to all 9 IRR database whois servers concurrently
- **AND** sends IRRd protocol commands (!g, !6, !i) to each server
- **AND** collects responses within a per-DB timeout of 10 seconds

#### Scenario: One or more DBs are unreachable
- **WHEN** 2 of 9 IRR databases are unreachable within the 10-second timeout
- **THEN** the system SHALL continue fetching from the remaining 7 reachable databases
- **AND** the system SHALL log a warning for each unreachable DB
- **AND** the system SHALL record the unreachable DB names in the sync run metadata

### Requirement: IRRd Protocol Support
The system SHALL use IRRd native protocol commands for IRR queries: `!g<ASN>` for IPv4 routes by origin, `!6<ASN>` for IPv6 routes by origin, `!i<set>,1` for recursive AS-SET member expansion, and `!s<src>` for setting the source filter.

#### Scenario: Query IPv4 routes for an ASN
- **WHEN** the system queries RADB for IPv4 routes of AS65530
- **THEN** the system sends `!gAS65530\n` to the RADB whois server
- **AND** parses the space-delimited prefix list response

#### Scenario: Expand an AS-SET recursively
- **WHEN** the system queries RIPE for members of AS-EXAMPLE
- **THEN** the system sends `!iAS-EXAMPLE,1\n` to the RIPE whois server
- **AND** receives all member ASNs and sub-AS-SETs recursively

### Requirement: Recursive AS-SET Expansion with Cycle Detection
The system SHALL recursively expand AS-SETs to resolve member ASNs, detecting and skipping circular references to prevent infinite loops.

#### Scenario: AS-SET with circular reference
- **WHEN** AS-A contains AS-B, and AS-B contains AS-A
- **THEN** the system SHALL detect the circular reference on the second encounter of AS-A
- **AND** skip the duplicate expansion
- **AND** log a warning about the circular reference

#### Scenario: Deeply nested AS-SET
- **WHEN** an AS-SET expands to more than 20 levels of recursion
- **THEN** the system SHALL stop expanding and log a warning about exceeding max recursion depth
- **AND** include all prefixes resolved up to the depth limit

### Requirement: Route-Set Detection and Handling
The system SHALL detect route-set objects (which contain direct prefixes rather than member ASNs) and use their prefix content directly, distinct from AS-SET expansion.

#### Scenario: Object is a route-set
- **WHEN** the IRRd `!i` response contains entries with `.` characters and no `AS` prefix
- **THEN** the system SHALL treat the response as direct prefixes (route-set)
- **AND** include the prefixes without further ASN expansion

#### Scenario: Object is an AS-SET
- **WHEN** the IRRd `!i` response contains entries with `AS` prefix
- **THEN** the system SHALL treat the response as member ASNs
- **AND** resolve each member ASN's routes via `!g` / `!6`

### Requirement: Prefix Source Attribution
The system SHALL track which IRR database each prefix was retrieved from, storing the source attribution per `(prefix, origin_asn, irr_source)` tuple.

#### Scenario: Same prefix from multiple DBs
- **WHEN** prefix 203.0.113.0/24 with origin AS65530 is found in both RADB and RIPE
- **THEN** the system SHALL deduplicate by `(prefix, origin_asn)` keeping a single entry
- **AND** record both RADB and RIPE as source attributions for that prefix

#### Scenario: Source attribution displayed in dashboard
- **WHEN** a user views prefix details in the dashboard
- **THEN** the system SHALL display which IRR database(s) each prefix was sourced from

### Requirement: Per-DB Response Caching
The system SHALL cache `!g` and `!6` responses per IRR database per ASN with a configurable TTL to avoid redundant queries when AS-SETs share member ASNs.

#### Scenario: Shared AS-SET members
- **WHEN** AS-SET-A and AS-SET-B both contain AS65530
- **AND** the system has already fetched AS65530's routes from RADB during this cycle
- **THEN** the system SHALL return the cached result for the second query
- **AND** not issue a duplicate whois query to RADB

### Requirement: Per-ASN IRR Database Override
The system SHALL allow per-ASN configuration to restrict queries to specific IRR databases when the authoritative source is known.

#### Scenario: ASN restricted to specific DB
- **WHEN** AS65530 is configured to query only RIPE
- **THEN** the system SHALL only query RIPE for that ASN
- **AND** skip all other IRR databases for that ASN

### Requirement: Direct Origin Lookup with AS-SET Fallback
The system SHALL attempt direct origin route lookup (!g/!6) first for each object, and fall back to AS-SET expansion (!i) only if direct lookup returns no results.

#### Scenario: ASN has directly registered routes
- **WHEN** AS65530 has routes registered directly under its aut-num in RADB
- **THEN** the system SHALL retrieve those routes via `!gAS65530` / `!6AS65530`
- **AND** not perform AS-SET expansion

#### Scenario: ASN has no direct routes but belongs to an AS-SET
- **WHEN** AS65530 has no routes registered directly, but AS-EXAMPLE contains AS65530
- **THEN** the system SHALL expand AS-EXAMPLE via `!iAS-EXAMPLE,1`
- **AND** resolve AS65530's routes from the AS-SET membership