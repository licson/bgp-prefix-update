## Purpose

Generate platform-specific prefix-list configurations from aggregated prefix data using Jinja2 templates.

## Requirements

### Requirement: Platform-Specific Prefix-List Config Generation
The system SHALL generate prefix-list configs in the native format for each target platform: Cisco IOS XR, Juniper JunOS, and Arista EOS.

#### Scenario: Generate Cisco IOS XR config
- **WHEN** generating config for a Cisco IOS XR router
- **THEN** the system SHALL produce a `prefix-set` configuration block
- **AND** use the format appropriate for IOS XR prefix-set syntax

#### Scenario: Generate Juniper JunOS config
- **WHEN** generating config for a Juniper JunOS router
- **THEN** the system SHALL produce a `policy-options prefix-list` configuration block
- **AND** use JunOS prefix-list syntax

#### Scenario: Generate Arista EOS config
- **WHEN** generating config for an Arista EOS router
- **THEN** the system SHALL produce an `ip prefix-list` / `ipv6 prefix-list` configuration block
- **AND** use Cisco-compatible prefix-list syntax supported by EOS

### Requirement: Customizable Prefix-List Naming
The system SHALL support customizable prefix-list name format strings per ASN, defaulting to `AS%d-PO` for IPv4 and `AS%d-PO-v6` for IPv6.

#### Scenario: Default naming format
- **WHEN** AS65530 has no custom naming format configured
- **THEN** the system SHALL generate prefix-lists named `AS65530-PO` (IPv4) and `AS65530-PO-v6` (IPv6)

#### Scenario: Custom naming format
- **WHEN** AS65530 is configured with format `CUSTOMER:%d` for IPv4
- **THEN** the system SHALL generate an IPv4 prefix-list named `CUSTOMER:65530`

### Requirement: Separate IPv4 and IPv6 Prefix-Lists
The system SHALL generate separate prefix-list configurations for IPv4 and IPv6 prefixes, using their respective naming formats.

#### Scenario: ASN has both IPv4 and IPv6 prefixes
- **WHEN** AS65530 has both IPv4 and IPv6 prefixes in the merged set
- **THEN** the system SHALL generate two distinct prefix-list entries
- **AND** the IPv4 prefix-list SHALL use the v4 naming format
- **AND** the IPv6 prefix-list SHALL use the v6 naming format

### Requirement: Config Generation via Jinja2 Templates
The system SHALL use Jinja2 templates for config generation, with one template per platform type.

#### Scenario: Template renders with prefix data
- **WHEN** generating a JunOS config for AS65530
- **THEN** the system SHALL render the JunOS Jinja2 template with the AS65530 prefix data
- **AND** produce a complete, syntactically valid JunOS prefix-list configuration block

### Requirement: Config Preview Before Push
The system SHALL allow operators to preview generated configs in the dashboard before they are pushed to routers.

#### Scenario: Preview config for a router
- **WHEN** an operator clicks "Preview" for a router in the dashboard
- **THEN** the system SHALL generate the config for that router
- **AND** display the rendered config text without pushing to the router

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