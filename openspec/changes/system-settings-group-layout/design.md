## Context

The System Settings page currently renders each settings group (`SETTINGS_GROUPS`) as a `Paper` element with `maxWidth: 600` stacked vertically. On modern widescreen monitors (~1920px+), this wastes ~60% of horizontal space while forcing vertical scrolling.

## Goals / Non-Goals

**Goals:**
- Display settings groups in a multi-column wrapping layout that uses available horizontal space
- Each group card maintains a fixed width (no stretching) so cards align in a neat grid
- Preserve all existing functionality (form state, dirty tracking, save, field rendering)
- Responsive: collapse to single column on narrow viewports

**Non-Goals:**
- Changing the settings data model, API, or backend
- Reorganizing which settings belong to which group
- Adding/removing settings or groups
- Modifying individual field layout within a group

## Decisions

1. **MUI Grid v2 with `wrap` layout** — Use a wrapping `Grid container` at the top level (outside individual Papers) instead of per-group grids. Grid items each hold one Paper group with a fixed width (e.g., 350px). This leverages the same grid API already used, keeps code consistent, and naturally handles wrapping.

2. **Fixed group width of 360px** — Chosen as a balance between content density and readability for the settings fields (text inputs, selects). At 360px, typical fields like "SMTP Host" render without truncation. Breakpoint-based sizing (`xs={12}` at small, auto-width otherwise) ensures single-column on mobile.

3. **Keep inner field layout unchanged** — Each field inside a group remains `xs={12}` (full width of the group card). No change to individual field sizing.

## Risks / Trade-offs

- [Overflow on very small screens] → Grid already handles `xs={12}` so groups stack on narrow viewports
- [Groups with few vs many fields look uneven] → Fixed width means groups with 1 field appear as large as groups with 4 fields; acceptable since group titles provide context