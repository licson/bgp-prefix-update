## ADDED Requirements

### Requirement: Brand Palette and Dual-Mode Theming
The system SHALL define a Crystal Quartz and Blue brand palette and derive two full semantic palettes from it: a light palette and a navy-tinted dark palette. Light mode SHALL use `#155FAC` (dark variant `#264D87`) as primary with white contrast text, `#F0F4FA` default background, and `#FFFFFF` paper. Dark mode SHALL use `#33A7E4` as primary with dark contrast text, and navy-tinted surfaces (default background, paper, divider derived from the brand hue). Success, warning, and error colors SHALL be sourced outside the brand palette (`#16A34A`, `#F59E0B`, `#EF4444`); info SHALL use brand blue (`#2E76C8`). All core text/background and primary/contrastText pairs SHALL meet WCAG AA contrast (≥4.5:1).

#### Scenario: Light mode palette applied
- **WHEN** the resolved theme mode is light
- **THEN** the MUI theme SHALL apply `#155FAC` as `primary.main` with `#FFFFFF` contrastText, `#264D87` as `primary.dark`, `#F0F4FA` as the default background, and `#FFFFFF` as paper

#### Scenario: Dark mode navy-tinted surfaces
- **WHEN** the resolved theme mode is dark
- **THEN** the MUI theme SHALL apply `#33A7E4` as `primary.main` with dark contrast text, and background/paper/divider surfaces tinted toward the brand hue rather than neutral gray

#### Scenario: Semantic colors are not brand blues
- **WHEN** a success, warning, or error indicator renders in either mode
- **THEN** it SHALL use the out-of-palette green, amber, or red respectively, and never a brand blue

### Requirement: Client-Side Theme Preference
The system SHALL store the theme preference (`light`, `dark`, or `auto`) client-side per browser and SHALL NOT derive theme state from any server response. The `auto` preference SHALL follow the browser's `prefers-color-scheme` and re-resolve when the OS preference changes. The preference SHALL persist across page loads in local storage.

#### Scenario: Preference persists across reloads
- **WHEN** a user selects "dark" and reloads the page
- **THEN** the dark palette SHALL apply without any server round-trip

#### Scenario: Auto follows the OS
- **WHEN** the preference is "auto" and the OS switches between light and dark
- **THEN** the resolved mode SHALL switch to match without a page reload

#### Scenario: Theme toggle in the app bar
- **WHEN** a user opens the theme menu from the app bar
- **THEN** the system SHALL offer Light, Dark, and Auto options reflecting and updating the stored preference

### Requirement: Typography and Density Tokens
The system SHALL use Inter as the primary typeface and JetBrains Mono as the monospace typeface, both self-hosted via fontsource, with a 13px base font size, 6px border radius, a 216px navigation drawer, and a 48px flat app bar with a bottom border. The theme SHALL provide `pageTitle` (18/600) and `sectionTitle` (11/600 uppercase letter-spaced) typography variants.

#### Scenario: Fonts load without a CDN
- **WHEN** the SPA loads in a network-isolated environment
- **THEN** Inter and JetBrains Mono SHALL be served from the app's own bundle

#### Scenario: Compact chrome
- **WHEN** the dashboard renders
- **THEN** the navigation drawer SHALL be 216px wide and the app bar 48px tall with a flat background and bottom divider

### Requirement: Compact Component Defaults
The theme SHALL bake compact defaults into MUI components so pages inherit density without per-page styling: small outlined buttons (28px height), small text fields, small tables with compact cell padding, flat bordered cards, 20px chips, uppercase letter-spaced list subheaders, compact navigation items with a primary-alpha selected state, full-screen dialogs below the `sm` breakpoint, and thin styled scrollbars.

#### Scenario: Buttons are compact by default
- **WHEN** a page renders a `Button` without explicit size or variant
- **THEN** it SHALL render small, outlined, 28px tall with no elevation

#### Scenario: Navigation item selected state
- **WHEN** the current route matches a navigation entry
- **THEN** the item SHALL show a primary-colored translucent background and primary-colored text and icon
