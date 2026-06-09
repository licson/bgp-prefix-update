## MODIFIED Requirements

### Requirement: Dry-Run Config Preview

The system SHALL allow operators to view the dry-run config output for routers with dry-run mode enabled, showing the generated config text without committing. The config output SHALL be rendered using virtualized DOM techniques to handle configs exceeding thousands of lines without browser performance degradation.

#### Scenario: View dry-run config text

- **WHEN** an operator views the dry-run preview for router-1
- **THEN** the system SHALL display the generated config text (not an SSH diff)
- **AND** indicate that the config has NOT been committed
- **AND** show the total number of lines in the output

#### Scenario: Dry-run preview with very long output

- **WHEN** the generated config is 10,000 lines long
- **THEN** the system SHALL render only the visible viewport lines using virtualization
- **AND** the browser SHALL maintain 60fps scrolling
- **AND** the "Copy to clipboard" operation SHALL copy the full 10,000 lines