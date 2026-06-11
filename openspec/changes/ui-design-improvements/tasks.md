## 1. Prerequisites

- [ ] 1.1 Confirm `upgrade-mui-v9` is merged and `ThemeProvider`/`CssBaseline` exist in `main.tsx`

## 2. Router Management Tabs

- [ ] 2.1 Create `web/src/pages/router-management/` directory
- [ ] 2.2 Create `web/src/pages/router-management/RoutersTab.tsx` by extracting router table, pagination, Add Router dialog, Config Preview dialog, and force-update progress from current `RouterManagement.tsx`
- [ ] 2.3 Create `web/src/pages/router-management/DeviceGroupsTab.tsx` by extracting group table, pagination, Add/Edit Group dialog, and router assignment dialog from current `DeviceGroups.tsx`
- [ ] 2.4 Create `web/src/pages/router-management/index.tsx` with `Tabs` and `TabPanel` (reuse pattern from `Exclusions.tsx`) wrapping `RoutersTab` and `DeviceGroupsTab`
- [ ] 2.5 Update `App.tsx` to point `/routers` to the new `router-management/index.tsx`
- [ ] 2.6 Remove `/device-groups` route from `App.tsx`
- [ ] 2.7 Remove "Device Groups" from `navItems` in `Layout.tsx`
- [ ] 2.8 Ensure `/routers` nav item highlights when on any router-related page
- [ ] 2.9 Delete or deprecate `web/src/pages/DeviceGroups.tsx`

## 3. System Settings Grouping

- [ ] 3.1 Update `SystemSettings.tsx` `KNOWN_SETTINGS` to support grouped rendering (group metadata or hardcoded grouping)
- [ ] 3.2 Replace single Paper with multiple Paper sections:
  - General: `display_name`, `timezone`
  - Appearance: `ui_theme`
  - Data Retention: `audit_log_retention_days`
  - SMTP Configuration: `smtp_host`, `smtp_port`, `smtp_user`, `smtp_password`
  - Integrations: `routinator_url`
- [ ] 3.3 Each section gets a `Typography variant="h6" gutterBottom` heading
- [ ] 3.4 Keep global Save button and dirty-tracking logic

## 4. Theme Setting Backend

- [ ] 4.1 Update `src/irr_daemon/web/routes_auth.py` `BootstrapResponse` to include `ui_theme: str`
- [ ] 4.2 Query `system_settings` for `ui_theme` in bootstrap endpoint; default to `"auto"` if missing
- [ ] 4.3 Add `ui_theme` to frontend `KNOWN_SETTINGS` with type `select` and options `[auto, light, dark]`

## 5. Theme Setting Frontend

- [ ] 5.1 Create `web/src/store/theme.ts`:
  - Store `mode: 'light' | 'dark' | 'auto'` and `resolvedMode: 'light' | 'dark'`
  - Derive `resolvedMode` from `mode` using `window.matchMedia('(prefers-color-scheme: dark)')` when `mode === 'auto'`
- [ ] 5.2 Update `web/src/theme.tsx` to read `resolvedMode` from the theme store instead of hardcoded `light`
- [ ] 5.3 Update `App.tsx` to read `ui_theme` from bootstrap and initialize the theme store
- [ ] 5.4 Update `SystemSettings.tsx` to render `ui_theme` as a `Select` dropdown in the Appearance section
- [ ] 5.5 Ensure theme switches immediately when the select changes (before save) for preview, and persists on save

## 6. Verification

- [ ] 6.1 Build and start stack with `docker compose up -d --build daemon`
- [ ] 6.2 Verify Router Management page shows two tabs and both function correctly
- [ ] 6.3 Verify System Settings shows grouped Papers and saves correctly
- [ ] 6.4 Verify theme toggles between light/dark/auto and respects browser preference
- [ ] 6.5 Verify no 404s or navigation issues after removing `/device-groups`
