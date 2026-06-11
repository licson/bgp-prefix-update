## Why

The frontend is currently on Material UI v6. MUI v9 is now available with improved accessibility, modern browser alignment, and removal of deprecated APIs. Upgrading keeps the UI stack current, reduces technical debt, and enables modern theming features required for the upcoming dark mode support. Staying on v6 blocks adoption of newer components and increases future migration cost.

## What Changes

- Upgrade `@mui/material` from `^6.0.0` to `^9.0.0`
- Upgrade `@mui/icons-material` from `^6.0.0` to `^9.0.0`
- Update `@emotion/react` and `@emotion/styled` to versions compatible with MUI v9
- Run MUI codemods to migrate deprecated Autocomplete APIs (`renderTags` → `renderValue`, `getTagProps` → `getItemProps`)
- Fix breaking changes manually:
  - `Grid item xs={12}` → `Grid size={{ xs: 12 }}` in `SystemSettings.tsx`
  - Verify `TextField inputProps` behavior (currently used for min/max on number inputs)
  - Verify `Dialog`, `Drawer`, `TablePagination` behavior changes
- Add `ThemeProvider` scaffolding in `main.tsx` with a dynamic theme factory
- Verify TypeScript compilation and basic page rendering after upgrade

## Capabilities

### New Capabilities
<!-- No new capabilities. This is a dependency upgrade. -->

### Modified Capabilities
<!-- No modified capabilities. This is a dependency upgrade. -->

## Impact

- **Frontend**: All `.tsx` pages using MUI components may need minor adjustments
- **Build**: Docker image rebuild required; `package.json` and `package-lock.json` will change
- **Risk**: MUI v9 drops support for older browsers (Chrome < 117, Safari < 17). The target deployment environment must support these versions.
