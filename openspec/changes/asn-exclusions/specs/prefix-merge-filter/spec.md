## MODIFIED Requirements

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