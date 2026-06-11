## 1. Prerequisites

- [x] 1.1 Confirm `upgrade-mui-v9` is merged and `ThemeProvider`/`CssBaseline` exist in `main.tsx`

## 2. Router Management Tabs

- [x] 2.1 Create `web/src/pages/router-management/` directory
- [x] 2.2 Create `web/src/pages/router-management/RoutersTab.tsx` by extracting router table, pagination, Add Router dialog, Config Preview dialog, and force-update progress from current `RouterManagement.tsx`
- [x] 2.3 Create `web/src/pages/router-management/DeviceGroupsTab.tsx` by extracting group table, pagination, Add/Edit Group dialog, and router assignment dialog from current `DeviceGroups.tsx`
- [x] 2.4 Create `web/src/pages/router-management/index.tsx` with `Tabs` and `TabPanel` (reuse pattern from `Exclusions.tsx`) wrapping `RoutersTab` and `DeviceGroupsTab`
- [x] 2.5 Update `App.tsx` to point `/routers` to the new `router-management/index.tsx`
- [x] 2.6 Remove `/device-groups` route from `App.tsx`
- [x] 2.7 Remove "Device Groups" from `navItems` in `Layout.tsx`
- [x] 2.8 Ensure `/routers` nav item highlights when on any router-related page
- [x] 2.9 Delete or deprecate `web/src/pages/DeviceGroups.tsx`

## 3. System Settings Grouping

- [x] 3.1 Update `SystemSettings.tsx` `KNOWN_SETTINGS` to support grouped rendering (group metadata or hardcoded grouping)
- [x] 3.2 Replace single Paper with multiple Paper sections:
  - General: `display_name`, `timezone`
  - Appearance: `ui_theme`
  - Data Retention: `audit_log_retention_days`
  - SMTP Configuration: `smtp_host`, `smtp_port`, `smtp_user`, `smtp_password`
  - Integrations: `routinator_url`
- [x] 3.3 Each section gets a `Typography variant="h6" gutterBottom` heading
- [x] 3.4 Keep global Save button and dirty-tracking logic

## 4. Theme Setting Backend

- [x] 4.1 Update `src/irr_daemon/web/routes_auth.py` `BootstrapResponse` to include `ui_theme: str`
- [x] 4.2 Query `system_settings` for `ui_theme` in bootstrap endpoint; default to `"auto"` if missing
- [x] 4.3 Add `ui_theme` to frontend `KNOWN_SETTINGS` with type `select` and options `[auto, light, dark]`

## 5. Theme Setting Frontend

- [x] 5.1 Create `web/src/store/theme.ts`:
  - Store `mode: 'light' | 'dark' | 'auto'` and `resolvedMode: 'light' | 'dark'`
  - Derive `resolvedMode` from `mode` using `window.matchMedia('(prefers-color-scheme: dark)')` when `mode === 'auto'`
- [x] 5.2 Update `web/src/theme.tsx` to read `resolvedMode` from the theme store instead of hardcoded `light`
- [x] 5.3 Update `App.tsx` to read `ui_theme` from bootstrap and initialize the theme store
- [x] 5.4 Update `SystemSettings.tsx` to render `ui_theme` as a `Select` dropdown in the Appearance section
- [x] 5.5 Ensure theme switches immediately when the select changes (before save) for preview, and persists on save

## 6. Verification

- [x] 6.1 Build and start stack with `docker compose up -d --build daemon`
- [x] 6.2 Verify Router Management page shows two tabs and both function correctly
- [x] 6.3 Verify System Settings shows grouped Papers and saves correctly
- [x] 6.4 Verify theme toggles between light/dark/auto and respects browser preference
- [x] 6.5 Verify no 404s or navigation issues after removing `/device-groups`
