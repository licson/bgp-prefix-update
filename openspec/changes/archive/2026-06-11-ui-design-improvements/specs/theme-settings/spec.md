## ADDED Requirements

### Requirement: System theme setting persists
The system SHALL store a `ui_theme` setting with values `auto`, `light`, or `dark`. The default value SHALL be `auto`.

#### Scenario: Admin saves theme setting
- **WHEN** an admin selects "Dark" in System Settings and clicks Save
- **THEN** the backend stores `ui_theme=dark` and the frontend applies the dark theme

#### Scenario: Auto mode follows browser preference
- **WHEN** `ui_theme` is set to `auto` and the browser prefers dark mode
- **THEN** the frontend renders in dark mode

### Requirement: Theme is available at bootstrap
The `/auth/bootstrap` endpoint SHALL include the current `ui_theme` value so the frontend can apply the correct theme before first paint.

#### Scenario: Bootstrap returns theme
- **WHEN** the frontend requests `/auth/bootstrap`
- **THEN** the response includes `ui_theme` equal to the stored setting or `auto` if unset

### Requirement: Router management uses tabs
The Router Management page SHALL display two tabs: "Routers" and "Device Groups". The Device Groups tab SHALL contain the same functionality as the former standalone Device Groups page.

#### Scenario: User navigates to Device Groups tab
- **WHEN** a user clicks the "Device Groups" tab on the Router Management page
- **THEN** the device groups table, add button, and management dialogs are visible

### Requirement: System settings are visually grouped
The System Settings page SHALL display settings organized into labeled Paper groups.

#### Scenario: Settings page shows groups
- **WHEN** a user visits System Settings
- **THEN** settings are visually separated into General, Appearance, Data Retention, SMTP, and Integrations sections
