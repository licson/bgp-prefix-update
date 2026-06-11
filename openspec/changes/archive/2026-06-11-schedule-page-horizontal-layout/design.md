## Context

The Schedule page at `web/src/pages/Schedule.tsx` displays two update schedule cards ("Update Fetch Schedule" and "Update Push Schedule") stacked vertically in separate `<Paper>` components. The rest of the page (schedule table, manual trigger buttons, recent tasks) is unaffected.

## Goals / Non-Goals

**Goals:**
- Horizontally align the two update schedule cards into a side-by-side row
- Each card occupies equal width within the row
- Maintain consistent spacing (gap) between cards matching the existing MUI theme spacing

**Non-Goals:**
- No functional changes to the schedule update logic
- No changes to any other page sections (table, trigger buttons, recent tasks)
- No responsive breakpoint behavior (cards will simply wrap on narrow screens via MUI flexbox wrap)

## Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Layout mechanism | MUI `<Box>` with `display: 'flex'` | The page already uses MUI Box + inline sx for layout. Using `<Grid>` would add unnecessary complexity for a two-item row. |
| Card width | `flex: 1` on each card | Both cards share equal space. This is the simplest approach and matches visual priority. |
| Wrapping | `flexWrap: 'wrap'` | On narrow viewports, cards will naturally stack rather than overflow. |

## Risks / Trade-offs

- **Narrow screens**: Cards will wrap to stacked layout on small viewports due to `flexWrap: 'wrap'` — acceptable, no regression from current behavior.