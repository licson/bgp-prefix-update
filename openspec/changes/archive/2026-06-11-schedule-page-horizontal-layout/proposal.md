## Why

The Schedule page currently stacks the "Update Fetch Schedule" and "Update Push Schedule" cards vertically, wasting horizontal space and requiring unnecessary scrolling. Aligning them side by side improves visual density and puts both schedule editors at a glance.

## What Changes

- Wrap the two update schedule `<Paper>` cards in a horizontal flex/grid container so they appear side by side instead of stacked
- Each card takes equal width within the row
- No functional changes — only layout/CSS changes

## Capabilities

### New Capabilities
*(none — this is a UI layout change within an existing capability)*

### Modified Capabilities
- `scheduling`: The schedule management page UI is updated to use a horizontal layout for the update schedule cards

## Impact

- **Frontend only**: `/web/src/pages/Schedule.tsx`
- No API, backend, or data model changes