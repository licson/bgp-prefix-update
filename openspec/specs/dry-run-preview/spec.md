## Purpose

Display generated router configuration text in a virtualized dialog for dry-run mode routers, allowing operators to preview configs without pushing to the router.

## Requirements

### Requirement: Virtualized Config Preview Display

The system SHALL display generated router config text in a dialog with virtualized rendering to handle output exceeding thousands of lines without browser performance degradation.

#### Scenario: View config preview for dry-run router

- **WHEN** an operator clicks "Preview Config" for a router with dry-run mode enabled
- **THEN** the system SHALL fetch the generated config from `GET /api/routers/{id}/preview`
- **AND** display the config text in a scrollable dialog
- **AND** use virtualized DOM rendering so only visible lines are in the DOM
- **AND** show the total line count in the dialog header

#### Scenario: Config output exceeds 1000 lines

- **WHEN** the generated config content is 3000 lines long
- **THEN** the system SHALL render only the lines visible in the viewport (typically ~30-50)
- **AND** the browser SHALL NOT freeze or lag during rendering, scrolling, or copy operations

#### Scenario: Copy config to clipboard

- **WHEN** an operator clicks the "Copy" button in the preview dialog
- **THEN** the system SHALL copy the full config text to the clipboard
- **AND** display a success snackbar notification

#### Scenario: Preview dialog layout

- **WHEN** the preview dialog is open
- **THEN** the header SHALL display "Config Preview for {router name}" and line count
- **AND** the toolbar SHALL include a "Copy" button
- **AND** the content area SHALL use a monospace font (`<pre>`) inside the virtualized container
- **AND** the dialog SHALL occupy at least 80% width and 70% height
