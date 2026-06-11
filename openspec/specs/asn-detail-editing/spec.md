## Purpose

Enable inline editing of ASN configuration on the ASN detail page with role-based access control.

## Requirements

### Requirement: Inline ASN Configuration Editing
The ASN detail page SHALL allow operators to edit the ASN's configuration fields (AS-SET, IRR source overrides, max prefix lengths, naming format, enabled status) directly on the page without navigating away.

#### Scenario: Enter edit mode
- **WHEN** an operator views the ASN detail page
- **AND** clicks an "Edit" or pencil icon on the overview card
- **THEN** display-only text fields SHALL switch to editable inputs
- **AND** all current values SHALL be pre-filled in the inputs

#### Scenario: Save configuration changes
- **WHEN** an operator modifies the AS-SET name
- **AND** clicks "Save"
- **THEN** the frontend SHALL send a PUT request to `/api/asns/{asn_id}` with the updated fields
- **AND** the backend SHALL update the ASN record
- **AND** the overview card SHALL display the updated values
- **AND** the system SHALL log the update in the audit log

#### Scenario: Cancel editing reverts changes
- **WHEN** an operator modifies fields and clicks "Cancel"
- **THEN** all fields SHALL revert to their original saved values
- **AND** the inputs SHALL switch back to display mode

#### Scenario: Validation on save
- **WHEN** an operator enters an invalid max-prefix-length (e.g., /33 for IPv4)
- **THEN** the frontend SHALL show a validation error
- **AND** the save request SHALL NOT be sent

### Requirement: Read-Only Viewers Cannot Edit
Users with the viewer role SHALL NOT see edit controls on the ASN detail page.

#### Scenario: Viewer sees read-only detail page
- **WHEN** a viewer navigates to an ASN detail page
- **THEN** the configuration fields SHALL be displayed as read-only text
- **AND** no Edit button SHALL be shown
