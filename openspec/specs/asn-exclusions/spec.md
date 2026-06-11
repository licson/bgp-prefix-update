## Purpose

Manage ASN-level exclusions to drop prefixes by origin ASN during the merge/filter step.

## Requirements

### Requirement: ASN Exclusion List
The system SHALL allow operators to add and remove ASN entries to an exclusion list. Prefixes whose origin ASN is in the exclusion list SHALL be fetched and tracked but excluded from the final generated prefix lists.

#### Scenario: Add ASN to exclusion list
- **WHEN** an operator adds ASN 64501 to the ASN exclusion list via the dashboard
- **THEN** the system SHALL store the exclusion entry with ASN, added_by, and added_at
- **AND** prefixes with origin ASN 64501 SHALL be dropped in subsequent fetch cycles during the merge/filter step

#### Scenario: Remove ASN from exclusion list
- **WHEN** an operator removes ASN 64501 from the ASN exclusion list
- **THEN** the system SHALL delete the exclusion entry
- **AND** prefixes with origin ASN 64501 SHALL no longer be dropped in subsequent fetch cycles

#### Scenario: View ASN exclusion list
- **WHEN** an operator navigates to the Exclusions page
- **THEN** the system SHALL display all ASN exclusion entries with their ASN number, who added them, and when

#### Scenario: List ASN exclusions via API
- **WHEN** a client requests `GET /api/exclusions/asns`
- **THEN** the system SHALL return all ASN exclusion entries

#### Scenario: Add ASN exclusion via API
- **WHEN** an admin sends `POST /api/exclusions/asns` with `{asn: 64501}`
- **THEN** the system SHALL create an ASN exclusion entry
- **AND** log the action in the audit log

#### Scenario: Remove ASN exclusion via API
- **WHEN** an admin sends `DELETE /api/exclusions/asns/64501`
- **THEN** the system SHALL remove the ASN exclusion entry
- **AND** log the action in the audit log

### Requirement: ASN Exclusions Filter in Merge Step
The system SHALL exclude prefixes whose origin ASN is in the ASN exclusion list during the prefix merge/filter step.

#### Scenario: Prefix dropped due to ASN exclusion
- **WHEN** ASN 64501 is in the ASN exclusion list
- **AND** the merge/filter step processes prefix 203.0.113.0/24 with origin ASN 64501
- **THEN** the system SHALL drop the prefix from the output
- **AND** record the drop reason as "asn excluded" in prefix history
