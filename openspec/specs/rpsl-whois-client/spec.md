## Purpose

Implement a text-based RPSL whois client for querying route objects and AS-SET members from whois servers that do not support the IRRd binary protocol.

## Requirements

### Requirement: RPSL whois client queries route objects by origin AS

The system SHALL implement a client that queries text-based RPSL whois servers for route objects by origin AS number.

#### Scenario: Successful v4 route query
- **WHEN** the client sends `-i origin AS152179` to whois.ripe.net
- **THEN** it SHALL return a list of IPv4 prefixes parsed from `route:` lines in the response

#### Scenario: Successful v6 route query
- **WHEN** the client sends `-i origin AS152179` to whois.ripe.net
- **THEN** it SHALL return a list of IPv6 prefixes parsed from `route6:` lines in the response

#### Scenario: Empty response (no routes)
- **WHEN** the client sends `-i origin AS99999` and the server returns `%ERROR:101: no entries found`
- **THEN** it SHALL return empty lists without raising an exception

#### Scenario: Invalid search key error
- **WHEN** the client sends an invalid query and the server returns `%ERROR:115: invalid search key`
- **THEN** it SHALL return empty lists without raising an exception

#### Scenario: Response with comment lines
- **WHEN** the response contains `%`-prefixed comment lines
- **THEN** those lines SHALL be ignored and only `route:` / `route6:` lines extracted

#### Scenario: Multiple route objects in one response
- **WHEN** the response contains multiple RPSL route objects separated by blank lines
- **THEN** all `route:` and `route6:` prefixes SHALL be collected

#### Scenario: Connection timeout
- **WHEN** the server does not respond within the configured timeout
- **THEN** the client SHALL raise a timeout exception

### Requirement: RPSL whois client queries AS-SET members

The system SHALL implement a method to query AS-SET members from a text-based RPSL whois server.

#### Scenario: Successful AS-SET query
- **WHEN** the client sends `AS152179:AS-CUSTOMERS` to whois.apnic.net
- **THEN** it SHALL return the list of members from the `members:` attribute (e.g., `["AS152179", "AS214483", ...]`)

#### Scenario: AS-SET not found
- **WHEN** the client sends a non-existent set name and the server returns `%ERROR:101: no entries found`
- **THEN** it SHALL return an empty list without raising an exception

#### Scenario: AS-SET object with other RPSL attributes
- **WHEN** the response contains an as-set object with `descr:`, `tech-c:`, `admin-c:`, etc. in addition to `members:`
- **THEN** only the `members:` attribute SHALL be parsed and returned

### Requirement: RPSL whois client handles connection lifecycle

The system SHALL open and close TCP connections per query, since text whois servers do not support persistent connections.

#### Scenario: Fresh connection per query
- **WHEN** the client executes two successive queries
- **THEN** each SHALL open a new TCP connection to the whois server

#### Scenario: Clean disconnect
- **WHEN** the client is done querying
- **THEN** it SHALL close the TCP connection cleanly

### Requirement: RPSL whois client connects via port 43

The system SHALL connect to whois servers on TCP port 43, the standard whois port.

#### Scenario: Default port
- **WHEN** the client is created with no port specified
- **THEN** it SHALL default to port 43

#### Scenario: Custom port
- **WHEN** the client is created with an explicit port
- **THEN** it SHALL use that port for the TCP connection

### Requirement: Server classification dispatches correct protocol

The system SHALL dispatch to the correct client protocol (IRRd binary vs RPSL text whois) based on a configuration field.

#### Scenario: RIPE uses RPSL whois
- **WHEN** fetching from RIPE
- **THEN** the system SHALL use the RPSL whois client

#### Scenario: RADB uses IRRd
- **WHEN** fetching from RADB
- **THEN** the system SHALL use the IRRd binary client

#### Scenario: LEVEL3 is skipped
- **WHEN** the server list is enumerated
- **THEN** LEVEL3 SHALL NOT be included