## 1. Dependency Updates

- [x] 1.1 Update `web/package.json`: bump `@mui/material` to `^9.0.0`, `@mui/icons-material` to `^9.0.0`, and `@emotion` packages to compatible versions
- [x] 1.2 Run `npm install` (or rebuild Docker image) to update lockfile and verify install succeeds

## 2. Codemod Migration

- [x] 2.1 Run `npx @mui/codemod@latest deprecations/autocomplete-props web/src`
- [x] 2.2 Inspect `ASNManagement.tsx` to verify `renderTags` → `renderValue` and `getTagProps` → `getItemProps` migration
- [x] 2.3 Fixed all TypeScript breaking changes found after upgrade:
  - Grid: `xs={12} md={6}` → `size={{ xs: 12, md: 6 }}` in `ASNDetail.tsx` (7 instances)
  - Grid: `item xs={6}` → `size={{ xs: 6 }}` in `RouterDetail.tsx` (6 instances)
  - Grid: `item xs={12}` → `size={{ xs: 12 }}` in `SystemSettings.tsx` (1 instance)
  - TextField: `inputProps` → `slotProps.htmlInput` in `ASNDetail.tsx` (2 instances)
  - TextField: `InputLabelProps` → `slotProps.inputLabel` in `AuditLog.tsx` (2 instances)
  - Select: fixed `e.target.value as string` type cast in `VaultManagement.tsx`

## 3. Manual Breaking Changes

- [x] 3.1 Fix `SystemSettings.tsx`: change `Grid item xs={12}` to `Grid size={{ xs: 12 }}` and remove `item` prop
- [x] 3.2 Fix `ASNDetail.tsx`: migrate `inputProps` to `slotProps={{ htmlInput: ... }}` and `Grid xs/md` to `Grid size={{ xs, md }}`
- [x] 3.3 Fix `RouterDetail.tsx`: migrate `Grid item xs={6}` to `Grid size={{ xs: 6 }}`
- [x] 3.4 Fix `AuditLog.tsx`: migrate `InputLabelProps` to `slotProps={{ inputLabel: ... }}`
- [x] 3.5 Fix `VaultManagement.tsx`: `Select` onChange type cast issue

## 4. ThemeProvider Scaffolding

- [x] 4.1 Create `web/src/theme.tsx` exporting a `createAppTheme(mode: 'light' | 'dark')` factory
- [x] 4.2 Update `web/src/main.tsx` to wrap `<App />` with `<ThemeProvider theme={theme}>` and `<CssBaseline />`
- [x] 4.3 Ensure the default theme mode is `light` (Phase 2 will wire dynamic switching)

## 5. Build & Verification

- [x] 5.1 Run `tsc --noEmit` in `web/` directory and fix all TypeScript errors
- [x] 5.2 Run `docker compose up -d --build daemon` and verify container starts
- [x] 5.3 Smoke-test pages: Login, ASNs, Routers, Exclusions, System Settings — all return 200
- [x] 5.4 Verify no visual regressions — API, SPA, client-side routes all functional