## MODIFIED Requirements

### Requirement: Exclusion List Management
The system SHALL allow operators to add and remove entries from the custom exclusion list and ASN exclusion list via the dashboard, in addition to the auto-synced bogon list.

#### Scenario: View exclusion list
- **WHEN** an operator navigates to the exclusion list management page
- **THEN** the system SHALL display all custom exclusion entries
- **AND** display all ASN exclusion entries
- **AND** display the current bogon list status (last sync time, entry count)

#### Scenario: Add custom exclusion
- **WHEN** an operator adds 100.64.0.0/10 (CGNAT space) to the exclusion list
- **THEN** the system SHALL add the prefix to the custom exclusion list
- **AND** drop any matching prefixes in subsequent fetch cycles

#### Scenario: Add ASN exclusion
- **WHEN** an operator adds ASN 64501 to the ASN exclusion list
- **THEN** the system SHALL add the ASN to the exclusion list
- **AND** drop any prefixes with origin ASN 64501 in subsequent fetch cycles

## ADDED Requirements

### Requirement: Tabbed Exclusion UI
The Exclusions page SHALL organize exclusion entries into tabs: "Prefix Exclusions", "ASN Exclusions", and "Bogon Status".

#### Scenario: Switch between exclusion tabs
- **WHEN** an operator clicks the "ASN Exclusions" tab
- **THEN** the page SHALL display the ASN exclusion list with add/remove controls
- **WHEN** the operator clicks the "Prefix Exclusions" tab
- **THEN** the page SHALL display the prefix exclusion list with add/remove controls