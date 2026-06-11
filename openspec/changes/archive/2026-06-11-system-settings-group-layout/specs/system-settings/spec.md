## MODIFIED Requirements

### Requirement: System Settings Page Grouping
The system SHALL display settings organized into labeled Paper groups on the System Settings page, arranged in a multi-column wrapping layout that uses available horizontal space.

#### Scenario: Settings page shows groups in multi-column layout
- **WHEN** an admin visits System Settings on a viewport wider than 720px
- **THEN** settings groups are arranged in a wrapping grid with multiple columns
- **AND** each group SHALL have a fixed width (no stretching to fill the container)
- **AND** groups SHALL wrap to new rows when horizontal space is insufficient
- **AND** each section SHALL have a heading and be wrapped in a separate Paper element

#### Scenario: Settings page stacks groups on narrow viewport
- **WHEN** an admin visits System Settings on a viewport narrower than 720px
- **THEN** all groups SHALL stack in a single vertical column
- **AND** each group SHALL take full width of the viewport