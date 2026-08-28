## MODIFIED Requirements

### Requirement: React Single-Page Application Frontend
The system SHALL provide a React single-page application (SPA) as the web dashboard UI, served as static files by the FastAPI backend, communicating with the backend exclusively via the REST API. The SPA SHALL resolve its theme mode (light/dark) entirely from a client-side preference and SHALL NOT consume theme state from the bootstrap response.

#### Scenario: Initial page load
- **WHEN** a user navigates to the dashboard root URL
- **THEN** the system SHALL serve the React SPA's `index.html`
- **AND** the React app SHALL bootstrap and render the login page

#### Scenario: Client-side routing
- **WHEN** a user navigates to `/asns` or `/routers` within the SPA
- **THEN** the React router SHALL handle the route change without a full page reload
- **AND** FastAPI SHALL serve `index.html` for any non-`/api/*` route to support client-side routing

#### Scenario: API communication
- **WHEN** the React app needs to fetch or modify data
- **THEN** it SHALL make HTTP requests to `/api/*` endpoints with the JWT token in the `Authorization` header
- **AND** the React app SHALL NOT rely on server-rendered HTML for any dashboard content

#### Scenario: ThemeProvider wraps the application
- **WHEN** the application mounts
- **THEN** all MUI components SHALL render inside a ThemeProvider with a resolved theme

#### Scenario: Theme mode resolves client-side
- **WHEN** the frontend receives the bootstrap response
- **THEN** the ThemeProvider SHALL NOT change palette mode based on bootstrap contents
- **AND** the resolved mode SHALL come from the client-side theme preference (light, dark, or auto following `prefers-color-scheme`)
