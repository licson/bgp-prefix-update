## Why

The dashboard currently renders with stock MUI defaults: system fonts, default palette, 64px app bar, loose spacing, and a plain centered-card login page. The sister project (dc-management-system) has a mature, compact, dual-mode theme module that this project should mirror for visual and structural parity — re-skinned with the Crystal Quartz and Blue palette so each product keeps its own identity.

## What Changes

- **New theme module** (`web/src/theme/`): port of DCMS's `palette.ts` + `index.ts` structure — per-mode semantic palettes (light + navy-tinted dark), Inter/JetBrains Mono typography, 13px base font, radius 6, density tokens (216px drawer, 48px app bar), `pageTitle`/`sectionTitle` variants, and ~20 compact component overrides. No ECharts theme (this project has no charts).
- **Crystal Quartz and Blue palette**: `#155FAC`/`#264D87` primary (light), `#33A7E4` (dark primary), out-of-palette semantic green/amber/red (blue cannot encode success or danger), `#F0F4FA` light background, navy-tinted dark surfaces (`#0B1524`/`#122036`).
- **Client-side theme preference**: theme store rewritten to DCMS pattern (`pref` light/dark/auto + `resolvedMode`, zustand `persist`, OS-preference listener) with a light/dark/auto toggle menu in the app bar.
- **BREAKING (internal)**: server-driven theming removed — the frontend no longer consumes `ui_theme` from `/auth/bootstrap`, the Appearance section is removed from the System Settings page, and `ui_theme` is dropped from backend settings defaults and the bootstrap response.
- **Auth pages**: port DCMS's `AuthLayout` (split-screen 40% brand panel with primary overlay + glass reflection; placeholder gradient until a banner image is supplied) and full `PageHeader` (list/detail/auth variants, breadcrumbs); rewrite `Login` on it (password visibility toggle, v9-clean `slotProps.input`); wrap `SetupWizard` in `AuthLayout`.
- **Functional remember-me**: login gains a checkbox that controls session persistence — checked persists token + username to `localStorage` (with username prefill); unchecked keeps the session memory-only (refresh logs out). Migration: existing stored auth is treated as remembered.
- **Component sweep**: `VirtualizedCodeBlock` moves to JetBrains Mono + palette surfaces (removing hardcoded `rgb(46,46,46)`/`grey.100`); all pages inherit compact density from theme overrides.

## Capabilities

### New Capabilities
- `theme-system`: Brand palette mapping, dual-mode theming with client-side persisted preference, typography/density tokens, compact component defaults, and layout density (drawer width, app bar height, content spacing).
- `auth-ui`: Split-screen auth layout for Login and Setup Wizard, shared PageHeader primitives (list/detail/auth variants with breadcrumbs), and client-side remember-me session persistence.

### Modified Capabilities
- `web-dashboard`: Theme mode selection changes from server-driven (`ui_theme` in bootstrap response) to a client-side persisted preference with light/dark/auto modes; bootstrap no longer carries theme state.
- `system-settings`: The `ui_theme` setting is removed — no Appearance section on the settings page, no `ui_theme` key in settings defaults, not served by `/auth/bootstrap`.

## Impact

- **Frontend**: `web/src/theme.tsx` (deleted, replaced by `web/src/theme/`), `store/theme.ts`, `store/auth.ts`, `App.tsx`, `main.tsx`, `components/Layout.tsx`, new `components/AuthLayout.tsx` + `components/PageHeader.tsx`, `pages/Login.tsx`, `pages/SetupWizard.tsx`, `pages/SystemSettings.tsx`, `components/VirtualizedCodeBlock.tsx`; all pages inherit theme overrides.
- **Backend**: `src/irr_daemon/web/routes_auth.py` (drop `ui_theme` from bootstrap response), `src/irr_daemon/web/routes_settings.py` (drop `ui_theme` default). No schema migration needed (`system_settings` is a key-value table).
- **Dependencies**: add `@fontsource/inter`, `@fontsource/jetbrains-mono` to `web/package.json`.
- **MUI**: project stays on `@mui/material` v9; DCMS's theme module ports cleanly (`defaultProps`/`styleOverrides` in `createTheme` remain valid in v9; none of the v9-removed override keys are used).
- **Docs**: `AGENTS.md` frontend stack line ("MUI 6") is outdated — update to v9 during this change.
