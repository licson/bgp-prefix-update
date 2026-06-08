## Purpose

Integrate RPKI validation via local Routinator instance, classify prefixes by RPKI status, and apply RPKI precedence rules when merging with IRR data.

## Requirements

### Requirement: RPKI Validation via Routinator
The system SHALL query the locally deployed Routinator instance via its HTTP API to validate prefixes against RPKI ROAs.

#### Scenario: Query Routinator for prefix validation
- **WHEN** the system validates prefix 203.0.113.0/24 with origin AS65530
- **THEN** the system SHALL send an HTTP request to the Routinator API
- **AND** receive a validation result of Valid, Invalid, or NotFound

#### Scenario: Routinator is unreachable
- **WHEN** the Routinator API returns a connection error or times out
- **THEN** the system SHALL log a warning that RPKI validation is unavailable
- **AND** proceed with IRR-only mode for the current fetch cycle
- **AND** record the Routinator outage in the sync run metadata

### Requirement: RPKI Validity Classification
The system SHALL classify each prefix's RPKI status as Valid, Invalid, or NotFound based on Routinator's response.

#### Scenario: Prefix is RPKI Valid
- **WHEN** prefix 203.0.113.0/24 with origin AS65530 has a matching ROA
- **THEN** the system SHALL classify the prefix as RPKI Valid

#### Scenario: Prefix is RPKI Invalid
- **WHEN** prefix 203.0.113.0/24 with origin AS65530 conflicts with an existing ROA
- **THEN** the system SHALL classify the prefix as RPKI Invalid

#### Scenario: Prefix is RPKI NotFound
- **WHEN** prefix 203.0.113.0/24 with origin AS65530 has no matching ROA
- **THEN** the system SHALL classify the prefix as RPKI NotFound

### Requirement: RPKI-Only Prefix Extraction
The system SHALL extract prefixes that exist in RPKI ROAs but not in IRR data, and include them in the merged prefix set.

#### Scenario: Prefix exists in RPKI but not IRR
- **WHEN** RPKI has a Valid ROA for 198.51.100.0/24 with origin AS65530
- **AND** IRR does not contain this prefix for AS65530
- **THEN** the system SHALL include 198.51.100.0/24 in the merged prefix set with RPKI source attribution

### Requirement: RPKI Merge with RPKI Precedence
The system SHALL merge IRR and RPKI prefix sets using RPKI precedence rules: drop RPKI-Invalid prefixes, keep Valid and NotFound IRR prefixes, and add RPKI-only Valid prefixes.

#### Scenario: IRR prefix is RPKI Invalid
- **WHEN** prefix 203.0.113.0/24 exists in IRR with origin AS65530
- **AND** RPKI classifies it as Invalid
- **THEN** the system SHALL drop the prefix from the merged set
- **AND** record the drop reason as "RPKI Invalid" in prefix history

#### Scenario: IRR prefix is RPKI Valid
- **WHEN** prefix 203.0.113.0/24 exists in IRR with origin AS65530
- **AND** RPKI classifies it as Valid
- **THEN** the system SHALL keep the prefix in the merged set
- **AND** record both IRR and RPKI as source attributions

#### Scenario: IRR prefix is RPKI NotFound
- **WHEN** prefix 203.0.113.0/24 exists in IRR with origin AS65530
- **AND** RPKI classifies it as NotFound
- **THEN** the system SHALL keep the prefix in the merged set
- **AND** record only IRR as source attribution