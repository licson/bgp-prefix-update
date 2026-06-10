## Why

The audit log filter bar currently uses plain text fields for username and action, requiring operators to know exact values. Adding an autocomplete username input, a dropdown for action type, and a date range picker will make the audit log significantly more usable for compliance review and troubleshooting.

## What Changes

- **Username autocomplete input** — as the user types, suggest matching usernames from the users table (or from distinct audit log entries)
- **Action dropdown** — replace the free-text action field with a dropdown populated from `GET /api/audit-logs/actions` (already exists)
- **Date range filter** — add start date and end date pickers to filter audit log entries by `created_at` range
- **Backend filter params** — add `date_from` and `date_to` query params to `GET /api/audit-logs`
- **Cleaner filter bar layout** — arrange filters in a horizontal row with proper spacing

## Capabilities

### New Capabilities
- (none — this is entirely a refinement of the existing audit log feature)

### Modified Capabilities
- `web-dashboard`: Update Audit Log Viewer requirements to specify autocomplete, dropdown, and date range filters instead of plain text fields

## Impact

- **Backend**: `routes_audit.py` — add `date_from`/`date_to` params; add `GET /api/audit-logs/usernames` endpoint for autocomplete suggestions
- **Frontend**: `AuditLog.tsx` — replace TextField with Autocomplete for username, with Select/dropdown for action, add DatePicker components for date range
- **Dependencies**: `@mui/x-date-pickers` (likely already present) for date range picker