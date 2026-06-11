## ADDED Requirements

### Requirement: ThemeProvider scaffolding exists
The frontend SHALL provide a Material UI ThemeProvider that supports light and dark palette modes.

#### Scenario: Application renders with ThemeProvider
- **WHEN** the application mounts
- **THEN** all MUI components render inside a ThemeProvider with a resolved theme

### Requirement: Dynamic theme factory supports mode switching
The theme factory SHALL accept a palette mode (`light`, `dark`, or derived from browser preference) and produce a valid MUI theme.

#### Scenario: Theme changes when mode prop changes
- **WHEN** the theme mode prop is updated
- **THEN** the ThemeProvider re-renders children with the new palette
