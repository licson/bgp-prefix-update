## Why

The System Settings page stacks all group cards vertically with a fixed max-width of 600px, leaving most of the viewport width unused on wide screens. As more settings groups are added, users must scroll excessively. Groups should use available horizontal space to reduce scrolling and present a denser, more balanced layout.

## What Changes

- Change the settings group layout from a single vertical column to a multi-column flex-wrap grid
- Each group Paper retains a fixed width (no stretching) so cards align neatly
- Groups flow into additional rows as needed when viewport width is insufficient
- The Save button remains below all groups
- All settings groups and their contents are otherwise unchanged

## Capabilities

### New Capabilities
<!-- No new capabilities introduced - this is a UI layout change within the existing system-settings capability. -->

### Modified Capabilities
- `system-settings`: Update the "System Settings Page Grouping" requirement to specify multi-column wrapping layout instead of single-column vertical stacking

## Impact

- `web/src/pages/SystemSettings.tsx`: Layout change only (Paper group wrapping, width constraints)
- No backend, API, database, or dependency changes