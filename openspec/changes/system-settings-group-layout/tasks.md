## 1. Layout Restructure

- [x] 1.1 Replace per-group `<Grid container>` with a single wrapping `<Grid container>` at the Paper group level in SystemSettings.tsx
- [x] 1.2 Remove `maxWidth: 600` from each group Paper so cards don't stretch to fill
- [x] 1.3 Set each Paper to a fixed width via `sx={{ width: 360 }}` or equivalent, with `xs={12}` on small breakpoints for single-column stacking

## 2. Responsive & Polish

- [x] 2.1 Verify the Save Settings button sits below all groups (not inside the group grid)
- [x] 2.2 Test on narrow viewport (<720px) that groups stack vertically full-width
- [x] 2.3 Test on wide viewport (>1200px) that groups display in multi-column wrapping layout