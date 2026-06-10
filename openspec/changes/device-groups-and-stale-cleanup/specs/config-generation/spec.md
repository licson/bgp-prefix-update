## ADDED Requirements

### Requirement: Stale Prefix List Removal Config Generation
The system SHALL generate platform-specific configuration commands to remove stale prefix lists. These removal commands SHALL be prependable to the standard generated config.

#### Scenario: Generate IOS XR stale removal block
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the system SHALL generate:
  - `no prefix-set AS9999-PO`
  - `no prefix-set AS9999-PO-v6`

#### Scenario: Generate JunOS stale removal block
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the system SHALL generate:
  - `delete policy-options policy-statement AS9999-PO`
  - `delete policy-options policy-statement AS9999-PO-v6`

#### Scenario: Generate EOS stale removal block
- **WHEN** stale names include `AS9999-PO` and `AS9999-PO-v6`
- **THEN** the system SHALL generate:
  - `no ip prefix-list AS9999-PO`
  - `no ipv6 prefix-list AS9999-PO-v6`

#### Scenario: Empty stale names produce no removal block
- **WHEN** there are no stale names
- **THEN** the system SHALL return an empty string for the removal block
- **AND** SHALL NOT include any removal commands in the combined config
