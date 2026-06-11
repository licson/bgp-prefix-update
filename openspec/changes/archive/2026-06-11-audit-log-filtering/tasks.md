## 1. Backend: Username Autocomplete and Date Range API

- [x] 1.1 Add `GET /api/users` query or `GET /api/audit-logs/usernames?search=` endpoint returning matching usernames (limit 10, ILIKE search)
- [x] 1.2 Add `date_from` and `date_to` optional query params to `GET /api/audit-logs`
- [x] 1.3 Update the audit log SQL query to apply `created_at >= date_from AND created_at <= date_to` when params are present

## 2. Frontend: Audit Log Filter Bar Improvements

- [x] 2.1 Replace username TextField with MUI Autocomplete component
- [x] 2.2 Wire autocomplete to the username search endpoint with debounced input (300ms)
- [x] 2.3 Replace action TextField with MUI Select dropdown populated from `GET /api/audit-logs/actions`
- [x] 2.4 Add date input fields for start date and end date (native `<input type="date">` since `@mui/x-date-pickers` not in dependencies)
- [x] 2.5 Arrange filters in a horizontal row with proper spacing and layout
- [x] 2.6 Wire all filter changes to update TanStack Query parameters

## 3. Verification

- [x] 3.1 Python syntax compiles
- [x] 3.2 TypeScript compiles