## Why

The current navigation has separate pages for Routers and Device Groups, adding cognitive load. The System Settings page presents all fields in one flat list with no visual hierarchy. The app lacks a light/dark mode setting, which is a standard modern UI expectation. These improvements consolidate related functionality, improve visual organization, and add theme support.

## What Changes

- **Merge Device Groups into Router Management**: Convert `DeviceGroups.tsx` into a tab inside `RouterManagement.tsx` (following the `Exclusions.tsx` tab pattern). Remove `/device-groups` route and sidebar nav item.
- **Group System Settings visually**: Organize settings into logical `<Paper>` groups (General, Appearance, Data Retention, SMTP, Integrations) with section headings.
- **Add UI theme setting**: Add `ui_theme` to backend system settings (values: `auto`, `light`, `dark`). Default to `auto` (follows browser preference). Frontend reads theme from bootstrap/settings and applies it via `ThemeProvider`.
- **Theme control location**: Theme selector lives only in System Settings page (admin-only), no app-bar toggle.

## Capabilities

### New Capabilities
- `theme-settings`: System-wide UI theme preference stored in backend settings, applied via MUI ThemeProvider with light/dark/auto modes.

### Modified Capabilities
<!-- No existing capability requirements are changing. -->

## Impact

- **Frontend**: `RouterManagement.tsx`, `SystemSettings.tsx`, `Layout.tsx`, `App.tsx`, `main.tsx`
- **Backend**: `routes_auth.py` (add `ui_theme` to bootstrap response)
- **Navigation**: Users lose `/device-groups` direct link; content moves to `/routers` tab
- **UX**: All users share the system theme setting (admin-controlled)
