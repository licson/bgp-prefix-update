## ADDED Requirements

### Requirement: Split-Screen Auth Layout
The system SHALL render authentication pages (Login, Setup Wizard) in a split-screen layout: at ≥900px viewport a brand panel occupies 40% width on the left with a solid brand fallback/gradient background, a 50%-opacity primary overlay, and a glass-reflection gradient, with the product icon, name, and version in high-contrast mode-dependent text; below 900px only the form panel renders full-width. The brand panel background SHALL be defined as a single image slot so a supplied banner asset can replace the placeholder gradient without structural changes.

#### Scenario: Wide viewport shows brand panel
- **WHEN** the login page renders at ≥900px width
- **THEN** a 40% brand panel SHALL appear left of the centered form panel with the brand gradient placeholder, overlay, and reflection treatment

#### Scenario: Narrow viewport hides brand panel
- **WHEN** the login page renders below 900px width
- **THEN** only the form panel SHALL render, full-width

### Requirement: Page Header Primitives
The system SHALL provide a shared `PageHeader` component with list, detail, and auth variants: list shows title with right-aligned actions (collapsing to an overflow menu on small screens); detail adds a back link, meta chips, and breadcrumbs derived from the route section; auth shows a centered card with title and optional subtitle. Breadcrumb section labels SHALL cover this project's routes (ASNs, Routers, Vault, Exclusions, Schedule, Audit Log, Users, Settings).

#### Scenario: Auth variant on the login card
- **WHEN** the login page renders
- **THEN** the header SHALL appear as a centered card with the display name as title

#### Scenario: Detail variant breadcrumbs
- **WHEN** a detail page renders with a back target
- **THEN** breadcrumbs SHALL show the section root and the back label without duplicating the section

### Requirement: Login Page UX
The login page SHALL render on the auth layout with username and password fields, a password visibility toggle, inline error display on failure, and a full-width contained submit button with loading state. Field composition SHALL use MUI v9 slot APIs (`slotProps.input`), not deprecated `InputProps`.

#### Scenario: Password visibility toggle
- **WHEN** a user activates the visibility affordance
- **THEN** the password field SHALL switch between masked and plain text

#### Scenario: Failed login shows inline error
- **WHEN** the backend rejects the credentials
- **THEN** an error alert SHALL render above the form fields

### Requirement: Remember-Me Session Persistence
The login page SHALL offer a functional "Remember me" checkbox controlling client-side session persistence. When checked, the auth state (token and profile) and username SHALL persist to local storage so the session survives reloads and the username is prefilled with the box pre-checked on the next visit. When unchecked, the session SHALL live in memory only — a page refresh ends it and no username is prefilled. Logout SHALL always clear persisted auth state. A pre-existing local-storage auth blob (from before this change) SHALL initialize as remembered so existing sessions are not lost.

#### Scenario: Remembered session survives reload
- **WHEN** a user logs in with "Remember me" checked and reloads the page
- **THEN** the user SHALL remain authenticated

#### Scenario: Non-remembered session ends on refresh
- **WHEN** a user logs in with "Remember me" unchecked and reloads the page
- **THEN** the user SHALL be returned to the login page with no pre-filled username

#### Scenario: Legacy auth storage migrates as remembered
- **WHEN** the app loads and finds a pre-change auth blob in local storage
- **THEN** the session SHALL be restored and the store initialized with `rememberMe = true`

#### Scenario: Logout clears storage
- **WHEN** a remembered user logs out
- **THEN** local storage auth state SHALL be removed and the next visit SHALL show an empty login form

### Requirement: Setup Wizard Auth Framing
The setup wizard SHALL render inside the same split-screen auth layout as the login page, with the wizard steps composing the form panel content.

#### Scenario: Wizard uses auth layout
- **WHEN** a fresh install serves the setup wizard
- **THEN** it SHALL render with the same brand panel and form panel structure as the login page
