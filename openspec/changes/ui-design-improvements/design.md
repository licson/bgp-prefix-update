## Context

The frontend has grown organically. Router Management and Device Groups are separate top-level pages despite being closely related (groups contain routers). System Settings is a flat form with no visual grouping. There is no theme support. These issues are purely UX/organizational and do not require backend architectural changes, except for persisting the theme preference.

## Goals / Non-Goals

**Goals:**
- Consolidate router-related management into a single tabbed page
- Make System Settings scannable with logical visual groups
- Add a system-wide light/dark/auto theme setting
- Default theme to browser preference when set to `auto`

**Non-Goals:**
- No per-user theme preference (system settings are admin-only)
- No app-bar quick-toggle for theme
- No changes to the settings API beyond accepting a new key
- No MUI v9 migration (handled in separate `upgrade-mui-v9` change)

## Decisions

- **Tab pattern reuse**: Use the same `Tabs` + `TabPanel` pattern already proven in `Exclusions.tsx`. This keeps UX consistent.
- **Extract sub-components**: `RouterManagement.tsx` currently holds ~250 lines. With Device Groups merged, it would exceed 400 lines. Extracting `RoutersTab.tsx` and `DeviceGroupsTab.tsx` keeps the page maintainable.
- **Theme lives in bootstrap**: `App.tsx` already calls `/auth/bootstrap` on mount. Adding `ui_theme` to the bootstrap response avoids a second network round-trip before rendering the correct theme.
- **Backend key-value store**: `system_settings` is already a key-value table. `ui_theme` is just another row. No migration needed.

## Risks / Trade-offs

- **[Risk]** Removing `/device-groups` breaks existing bookmarks → **Mitigation**: Add a temporary redirect from `/device-groups` to `/routers`, or accept the breakage (internal tool, low external bookmark risk).
- **[Risk]** Admin-only theme control may frustrate non-admin users → **Mitigation**: This is an explicit product decision. If feedback arises, a future change can add per-user preference.
- **[Risk]** `ThemeProvider` added in the MUI v9 change must be in place before this change can apply theme logic → **Mitigation**: This change depends on `upgrade-mui-v9` being completed first.

## Migration Plan

1. Ensure `upgrade-mui-v9` is merged and `ThemeProvider` exists
2. Refactor `RouterManagement.tsx` into tabbed page with extracted tabs
3. Remove `/device-groups` route and nav item
4. Redesign `SystemSettings.tsx` with grouped Paper elements
5. Add `ui_theme` to bootstrap backend/frontend
6. Wire theme store to `ThemeProvider`

## Open Questions

- None identified at this time.
