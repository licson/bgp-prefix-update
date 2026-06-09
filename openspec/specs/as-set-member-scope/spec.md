## Purpose

Track AS-SET member ASNs discovered during IRR expansion and include RPKI-only prefixes for all scoped ASNs (primary and members) during prefix merging.

## Requirements

### Requirement: Fetcher tracks AS-SET member ASNs

The fetcher SHALL collect the set of all ASNs discovered during AS-SET expansion and expose them on the FetchResult.

#### Scenario: AS-SET members populated from IRRd expansion
- **WHEN** an IRRd database expands `AS152179:AS-CUSTOMERS` and discovers `[AS152179, AS214483, AS148996, AS215595, AS210542, AS136739, AS7361]`
- **THEN** `FetchResult.as_set_member_asns` SHALL contain `{152179, 214483, 148996, 215595, 210542, 136739, 7361}`

#### Scenario: AS-SET members populated from RPSL whois expansion
- **WHEN** an RPSL whois database expands the same AS-SET
- **THEN** the same member ASNs SHALL be included in `FetchResult.as_set_member_asns`

#### Scenario: No AS-SET configured
- **WHEN** an ASN has no AS-SET configured
- **THEN** `FetchResult.as_set_member_asns` SHALL be empty or contain only the primary ASN

#### Scenario: Deduplication across databases
- **WHEN** the same member ASN is discovered from multiple databases (e.g., RADB and APNIC)
- **THEN** it SHALL appear only once in the union set

### Requirement: Merger includes RPKI-only prefixes for all scoped ASNs

The merger SHALL include RPKI-only prefixes for the union of IRR-origin ASNs and AS-SET member ASNs.

#### Scenario: RPKI-only prefix for primary ASN
- **WHEN** AS152179 has an IRR route object and also has an RPKI-only prefix (in RPKI but not in IRR)
- **THEN** that prefix SHALL be included in the merged result

#### Scenario: RPKI-only prefix for AS-SET member with no IRR records
- **WHEN** AS136739 is a member of `AS152179:AS-CUSTOMERS` but has zero IRR route objects in any database
- **AND** AS136739 has a valid RPKI ROA (e.g., `2401:f6a0::/32`)
- **THEN** that RPKI-only prefix SHALL be included in the merged result

#### Scenario: RPKI-only prefix for AS-SET member with IRR records
- **WHEN** AS214483 is a member of `AS152179:AS-CUSTOMERS` and has IRR route objects
- **AND** AS214483 has additional RPKI ROAs not in IRR
- **THEN** those RPKI-only prefixes SHALL be included in the merged result

#### Scenario: RPKI-only prefix for unrelated ASN excluded
- **WHEN** an ASN is neither the primary ASN nor an AS-SET member
- **THEN** its RPKI-only prefixes SHALL NOT be included

### Requirement: SyncRunner passes AS-SET member ASNs to merger

The sync runner SHALL forward `as_set_member_asns` from `FetchResult` to `PrefixMerger.merge()`.

#### Scenario: AS-SET member ASNs propagated
- **WHEN** `SyncRunner.run_fetch_cycle()` completes IRR fetching
- **THEN** it SHALL call `merger.merge(fetch_result.prefixes, as_set_member_asns=fetch_result.as_set_member_asns)`

#### Scenario: No AS-SET member ASNs
- **WHEN** `FetchResult.as_set_member_asns` is empty
- **THEN** it SHALL be passed as an empty set (not None) to maintain scoping behavior