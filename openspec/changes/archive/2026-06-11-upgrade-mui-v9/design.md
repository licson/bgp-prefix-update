## Context

The frontend (`web/`) uses Material UI v6 with React 18 and Vite. The migration target is MUI v9, which assumes a v7 baseline. The codebase is small (~15 component files) and does not use advanced MUI features like JSS, custom theme overrides, or `GridLegacy`. The only deprecated APIs found are `Autocomplete renderTags` and `getTagProps` in `ASNManagement.tsx`. Most components use standard props and `sx` styling, which port cleanly.

## Goals / Non-Goals

**Goals:**
- Upgrade to MUI v9 with zero runtime errors
- Fix all TypeScript compile errors caused by the upgrade
- Scaffold `ThemeProvider` so Phase 2 (UI Design Improvements) can build on it
- Preserve all existing visual behavior

**Non-Goals:**
- No visual redesign (that happens in the separate `ui-design-improvements` change)
- No new components or pages
- No changes to backend code

## Decisions

- **Direct v6 → v9 bump with codemods**: Instead of stepping through v7 and v8 manually, we will bump directly to v9 and run the relevant `@mui/codemod` deprecations. The codebase surface is small enough that manual fixes after codemod are manageable.
- **Add `ThemeProvider` in this change**: Although theming is a UI concern, MUI v9 strongly prefers explicit theme configuration. Adding the provider now prevents double-work and gives us a clean baseline.
- **Keep `@emotion/react`/`@emotion/styled`**: MUI v9 still uses Emotion as the default styling engine. No engine switch needed.

## Risks / Trade-offs

- **[Risk]** Codemods may miss edge cases or introduce subtle type errors → **Mitigation**: Full TypeScript compile check (`tsc --noEmit`) before considering this change complete.
- **[Risk]** Browser support gap (MUI v9 drops Chrome < 117, Safari < 17) → **Mitigation**: Confirm deployment target browsers meet these requirements.
- **[Risk]** `TablePagination` now formats numbers with `Intl.NumberFormat` by default → **Mitigation**: Visual check on RouterManagement and DeviceGroups tables; opt out via custom `labelDisplayedRows` if needed.
- **[Risk]** `ButtonBase` disabled event handling changes may affect `IconButton` in `RouterManagement.tsx` (dry-run toggle) → **Mitigation**: Manual click-test after upgrade.

## Migration Plan

1. Update `web/package.json`
2. Run `npm install` (or let Docker build handle it)
3. Run codemods: `npx @mui/codemod@latest deprecations/autocomplete-props web/src`
4. Fix `SystemSettings.tsx` `Grid` props
5. Fix any remaining TypeScript errors
6. Add `ThemeProvider` and `theme.tsx`
7. Build and smoke-test

## Open Questions

- None identified at this time.
