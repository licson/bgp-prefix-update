## 1. Theme module and fonts

- [x] 1.1 Add `@fontsource/inter` (400/500/600/700) and `@fontsource/jetbrains-mono` (400/500/600) to `web/package.json` and import the CSS in `web/src/main.tsx`
- [x] 1.2 Create `web/src/theme/palette.ts`: brand ramp (`#264D87`, `#155FAC`, `#2E76C8`, `#33A7E4`, `#E6EDF9`), SEMANTIC (success `#16A34A`, info `#2E76C8`, warning `#F59E0B`, error `#EF4444`, neutral `#6B7280`), `PALETTE_LIGHT` (primary `#155FAC`/`#264D87`, bg `#F0F4FA`/paper `#FFFFFF`), `PALETTE_DARK` (primary `#33A7E4`, navy-tinted surfaces `#0B1524`/`#122036`/divider `#24344D`, text `#E6EDF9`/`#8FA3BF`), `getPalette()` — no chart sub-object
- [x] 1.3 Create `web/src/theme/index.ts`: port DCMS `buildTheme()` — Inter/JetBrains Mono families, fontSize 13, radius 6, `DRAWER_WIDTH=216`, `APP_BAR_HEIGHT=48`, `pageTitle`/`sectionTitle` variants with MUI module augmentation, and the full component override set (Button/TextField/OutlinedInput/Table/TableCell/Card/CardContent/Chip/AppBar/Toolbar/Tab/Drawer/ListItemButton/ListItemIcon/ListSubheader/Dialog/Tooltip/CssBaseline/Container)
- [x] 1.4 Delete `web/src/theme.tsx`; rewire `main.tsx`/`App.tsx` to `buildTheme(resolvedMode)` via `useMemo` (DCMS App wiring pattern)
- [x] 1.5 Verify: `npm install` and `npm run build` (or tsc) pass in `web/`

## 2. Client-side theme store

- [x] 2.1 Rewrite `web/src/store/theme.ts` to the DCMS pattern: `pref` ('light'|'dark'|'auto') + `resolvedMode`, `setPref`, zustand `persist` with key `bgp-theme-v1`, OS `matchMedia` listener re-resolving 'auto'
- [x] 2.2 Verify: preference survives reload; auto follows OS toggle without reload

## 3. Remove server-driven theming

- [x] 3.1 Remove `ui_theme` consumption from `web/src/App.tsx` bootstrap effect
- [x] 3.2 Remove the Appearance section, `ui_theme` field config, and its special-case handler from `web/src/pages/SystemSettings.tsx`
- [x] 3.3 Remove `ui_theme` from the bootstrap response in `src/irr_daemon/web/routes_auth.py` and from settings defaults in `src/irr_daemon/web/routes_settings.py`
- [x] 3.4 Verify: `/auth/bootstrap` response has no `ui_theme`; settings page renders without Appearance; backend tests still pass

## 4. Layout density and theme toggle

- [x] 4.1 Rework `web/src/components/Layout.tsx`: use `DRAWER_WIDTH`/`APP_BAR_HEIGHT` tokens, flat AppBar with bottom border and `background.default`, main content `p: { xs: 1.5, sm: 2, md: 3 }` with `minWidth: 0`
- [x] 4.2 Add the theme toggle icon button + Light/Dark/Auto menu to the AppBar (icon reflects `pref`/`resolvedMode`, selected item marks `pref`)
- [x] 4.3 Verify: drawer 216px, app bar 48px, nav items compact with primary-alpha selected state in both modes

## 5. Auth pages

- [x] 5.1 Port `web/src/components/AuthLayout.tsx`: split-screen ≥900px, 40% brand panel with gradient placeholder (single `backgroundImage` slot for the future banner asset), 50% primary overlay, glass-reflection gradient, product icon/name/version, form panel below 900px
- [x] 5.2 Port full `web/src/components/PageHeader.tsx`: list/detail/auth variants, action collapse to overflow menu <600px, breadcrumb derivation with this project's section map (asns, routers, vault, exclusions, schedule, audit-log, users, settings)
- [x] 5.3 Rewrite `web/src/pages/Login.tsx` on AuthLayout + PageHeader auth variant: username/password with visibility toggle via `slotProps.input`, inline error alert, full-width contained submit with loading state, display name as title
- [x] 5.4 Wrap `web/src/pages/SetupWizard.tsx` in AuthLayout (wizard steps as form panel content)
- [x] 5.5 Verify: login and setup render correctly at ≥900px and below; failed login shows inline error

## 6. Functional remember-me

- [x] 6.1 Extend `web/src/store/auth.ts`: `rememberMe` + `rememberedUsername`; `setAuth` persists to localStorage only when remembered (plus username for prefill); memory-only otherwise; `logout` always clears storage; legacy `localStorage.auth` initializes `rememberMe = true`
- [x] 6.2 Add the Remember-me checkbox to the login page (pre-checked when a remembered username exists; prefills the username field)
- [x] 6.3 Verify all four scenarios: remembered reload stays authenticated; unchecked reload logs out with no prefill; legacy blob restores session as remembered; logout clears storage

## 7. Component sweep and docs

- [x] 7.1 `web/src/components/VirtualizedCodeBlock.tsx`: switch to `MONO_FAMILY` and palette-driven surfaces (remove hardcoded `rgb(46,46,46)`/`grey.100`)
- [x] 7.2 Sweep `web/src/pages/` for page-level spacing that fights the compact density (oversized `p:`/`mt:` values, explicit font sizes) and align to theme tokens; replace any deprecated MUI v8- prop usage (`InputProps` → `slotProps.input`)
- [x] 7.3 Update `AGENTS.md` frontend stack line to MUI v9

## 8. End-to-end verification

- [x] 8.1 `npm run build` in `web/` clean; backend test suite passes
- [x] 8.2 `docker compose up -d --build daemon` and smoke-test both modes: login, dashboard nav, a detail page, VirtualizedCodeBlock, dialogs — check WCAG contrast on chips/alerts
- [x] 8.3 Confirm commits are grouped per task section (one logical commit per group, per AGENTS.md)
