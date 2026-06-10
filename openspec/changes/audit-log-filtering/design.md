## Context

The audit log page has a filter bar with two plain text fields: Username and Action. A `GET /api/audit-logs/actions` endpoint already returns distinct action types. No date range filtering exists. The table loads all matching records at once (pagination is handled by the separate `table-pagination-and-search` change).

## Goals / Non-Goals

**Goals:**
- Replace username text field with an Autocomplete component that suggests matching usernames
- Replace action text field with a Select dropdown populated from the existing `/api/audit-logs/actions` endpoint
- Add date range filter with start and end date pickers
- Add `date_from` and `date_to` query params to the backend
- Add a `GET /api/users` or `GET /api/audit-logs/usernames` endpoint for autocomplete suggestions

**Non-Goals:**
- No changes to pagination (handled by `table-pagination-and-search`)
- No changes to audit log backend logic beyond adding date filter params

## Decisions

1. **Username autocomplete from users table** — Query `SELECT DISTINCT username FROM users WHERE username ILIKE $1` with a `%search%` pattern. Alternatively, the existing `GET /api/users` (admin-only) can be used. Since the audit log viewer also requires admin access, this is acceptable.
2. **Action dropdown from existing endpoint** — The `GET /api/audit-logs/actions` endpoint already returns distinct actions. No backend changes needed for the dropdown.
3. **Date range via MUI X DatePicker** — Use MUI X DatePicker components with `@mui/x-date-pickers` for start/end date selection. Format dates as ISO strings for the backend.
4. **Backend filter params** — `date_from` and `date_to` are optional query params applied as `created_at >= $date_from AND created_at <= $date_to` in the WHERE clause.

## Risks / Trade-offs

- **[Username autocomplete with many users]** For large deployments with hundreds of users, the autocomplete query should be debounced and limited. *Mitigation: Limit results to 10 suggestions and debounce input by 300ms.*