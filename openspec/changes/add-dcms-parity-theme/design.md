## Context

The dashboard frontend (`web/`) renders with stock MUI v9 defaults; the only theming is a bare `createTheme({ palette: { mode } })` in `web/src/theme.tsx` driven by `ui_theme` from the server bootstrap response. The sister project dc-management-system (DCMS) has a mature theme module (`web/src/theme/{palette.ts,index.ts,echarts.ts}`) built on MUI v6: per-mode semantic palettes, Inter typography, 13px base, compact component overrides, a persisted light/dark/auto client preference, split-screen auth pages, and density tokens. This change ports that architecture wholesale, re-skinned with the Crystal Quartz and Blue palette:

```
#264D87  #155FAC  #2E76C8  #33A7E4  #E6EDF9   (brand ramp, dark → light)
```

Constraints: this project is on MUI v9 (DCMS on v6 — user will upgrade DCMS later, so code written here should be v9-clean and backportable); no chart library exists here; source is copied into the Docker image at build time (rebuild required to see changes).

## Goals / Non-Goals

**Goals:**
- Structural parity with DCMS's theme module: same file layout, same tokens, same component override set, same auth-page patterns.
- Distinct brand identity via Crystal Quartz and Blue with WCAG AA contrast in both modes.
- Client-side theme preference (light/dark/auto) persisted per browser, with OS-preference following.
- Compact density across all existing pages without per-page rewrites (theme-level defaults).
- Functional client-side remember-me on the login page.

**Non-Goals:**
- ECharts theme registration (no charts in this project).
- Porting DCMS's `FullBleedContext` or weathermap/nav-section machinery beyond what Layout needs.
- Any backend schema migration (none needed).
- Backporting this theme to DCMS (separate future work).

## Decisions

### D1 — Palette mapping and the semantic inversion
Light mode primary is `#155FAC` (6.4:1 on white) with dark variant `#264D87`; dark mode primary is `#33A7E4` with near-black contrast text (6.9:1). DCMS's brand green doubles as its success color; blue cannot encode success or danger, so success (`#16A34A`), warning (`#F59E0B`), error (`#EF4444`) are sourced outside the brand palette, and `info` takes brand blue (`#2E76C8`). Light page background is `#F0F4FA` — a half-step toward `#E6EDF9`, which at 61% saturation reads too tinted as a page fill; paper stays `#FFFFFF`. Dark text reuses `#E6EDF9` (Pastel Snow) as primary-on-dark.

*Alternative rejected*: `#2E76C8` as light primary (4.6:1 — passes AA but marginal for small text).

### D2 — Navy-tinted dark surfaces
Dark mode surfaces derive from the brand hue instead of DCMS's neutral charcoal: default `#0B1524`, paper `#122036`, divider `#24344D`, text-secondary `#8FA3BF`. The palette's identity is blue; tinted surfaces keep dark mode on-brand with no contrast cost (primary contrast text darkens to `#0C1524`).

### D3 — Theme store replaces server-driven theming
Adopt DCMS's shape: `pref: 'light' | 'dark' | 'auto'` + derived `resolvedMode`, zustand `persist` middleware under key `bgp-theme-v1`, OS `matchMedia` listener re-resolving on change. Remove the `ui_theme` plumbing end-to-end (bootstrap response field, settings default, settings page Appearance section) so no dead setting remains. Theme becomes a per-browser concern; each operator picks their own.

*Alternative rejected*: keeping `ui_theme` as a server-side default with client override — two sources of truth, confusing precedence, and the user chose client-only.

### D4 — Theme module ports verbatim minus charts
`web/src/theme/palette.ts` mirrors DCMS's structure (BRAND_RAMP, SEMANTIC, per-mode `Palette` objects, `getPalette()`) but drops the chart sub-object and `hashColor` — the `Palette` interface is slimmer. `web/src/theme/index.ts` is a near-verbatim port: `buildTheme(resolvedMode)` with Inter/JetBrains Mono, fontSize 13, borderRadius 6, `DRAWER_WIDTH = 216`, `APP_BAR_HEIGHT = 48`, `pageTitle`/`sectionTitle` typography augmentation, and the full component-override set (Button 28px, Chip 20px, small TextFields/Tables, flat bordered Cards, 48px flat AppBar, compact nav ListItemButton with primary-alpha active state, thin scrollbars, dialog full-screen below sm). MUI v9 compatibility verified against the official upgrade guide: theme-level `defaultProps` and `styleOverrides` remain valid; DCMS uses none of the v9-removed CSS-class override keys.

### D5 — Fonts via fontsource
Add `@fontsource/inter` (400/500/600/700) and `@fontsource/jetbrains-mono` (400/500/600), imported in `main.tsx` exactly as DCMS does. Self-hosted (no CDN), consistent with the air-gapped deployment posture. `VirtualizedCodeBlock` switches its hardcoded `rgb(46,46,46)`/`grey.100` surfaces to palette tokens and its font to `MONO_FAMILY`.

### D6 — Auth pages
Port `AuthLayout` (≥md: 40% brand panel + form panel; below md: form only) and the **full** `PageHeader` (list/detail/auth variants, breadcrumb derivation with this project's section map: ASNs, Routers, Vault, Exclusions, Schedule, Audit Log, Users, Settings). The brand panel ships with a placeholder treatment — solid `primary.dark` → `primary.main` gradient under the standard 50% overlay + glass-reflection sheen — behind a single `backgroundImage` value that swaps to the user-supplied banner asset later. `Login` is rewritten on `AuthLayout` with `PageHeader variant="auth"`, password visibility toggle using v9-clean `slotProps.input` (not deprecated `InputProps`), error alert, contained submit. `SetupWizard` renders inside `AuthLayout` too (wizard steps replace the form body).

### D7 — Functional remember-me
`store/auth.ts` currently always writes token+profile to `localStorage`. The store gains `rememberMe` + `rememberedUsername`: when checked, `setAuth` persists auth state and the username (prefill + pre-checked checkbox next visit); when unchecked, state lives in memory only — a refresh ends the session. `logout()` always clears storage. Migration: an existing `localStorage.auth` blob (pre-change users) initializes `rememberMe = true` so nobody is logged out by the upgrade.

*Alternative rejected*: backend long-lived tokens — changes JWT issuance scope for a checkbox convenience.

### D8 — Theme toggle in the app bar
DCMS pattern: icon button reflecting `pref`/`resolvedMode` opening a 3-item menu (Light/Dark/Auto with selected state). Placed in the compact 48px AppBar next to notifications.

## Risks / Trade-offs

- [Some page has hand-rolled spacing that fights the new density] → Component overrides carry most of the compactness; sweep pages for `p: 3`-style page-level padding and local fontSize tweaks during the component-sweep task; fix case by case.
- [WCAG edge cases in tinted dark surfaces] → Contrast ratios are pre-computed for the core pairs (primary/text/background); a verification task re-checks chips and alerts in both modes.
- [v9 runtime drift vs DCMS's v6-tested overrides] → Build + visual smoke test of both modes post-port; v9 upgrade guide audit done in advance (only page-level `InputProps` usage needed fixing).
- [Removing `ui_theme` breaks any client that reads it] → Bootstrap response field is additive-removal on an internal API; only consumer is this SPA, updated in the same change.
- [Remember-me unchecked surprises users who expect persistence] → Existing sessions migrate as remembered=true; the checkbox is visible with standard semantics.
- [Banner placeholder looks plain until the image arrives] → Placeholder uses the brand gradient so it reads intentional; swap is a one-line change.

## Migration Plan

1. Build and deploy the daemon image (`docker compose up -d --build daemon`).
2. On first load: legacy `localStorage.auth` is honored (remembered=true); theme defaults to `auto` (no `bgp-theme-v1` key yet).
3. Rollback: `git revert` + rebuild; legacy theme path (`ui_theme`) is gone after rollback but was default `auto` anyway.

## Open Questions

- Banner image asset for the auth brand panel (user will supply; placeholder ships first).
