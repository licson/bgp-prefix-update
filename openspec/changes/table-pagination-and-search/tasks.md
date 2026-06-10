## 1. Backend: Pagination Helper and ASN Management

- [x] 1.1 Create reusable `paginated_response` helper that wraps items with `{items, total, limit, offset}`
- [x] 1.2 Add `limit`, `offset`, and `search` query params to `GET /api/asns` endpoint
- [x] 1.3 Update SQL query in ASN list endpoint to apply LIMIT/OFFSET and ILIKE search on `asn::text` and `as_set`
- [x] 1.4 Return wrapped `{items, total, limit, offset}` response from ASN list endpoint

## 2. Backend: Router, Vault, and Audit Log Pagination

- [x] 2.1 Add `limit` and `offset` query params to `GET /api/routers` endpoint
- [x] 2.2 Update router list SQL query with LIMIT/OFFSET and return wrapped response
- [x] 2.3 Add `limit` and `offset` query params to `GET /api/vault` endpoint
- [x] 2.4 Update vault list SQL query with LIMIT/OFFSET and return wrapped response
- [x] 2.5 Add `limit` and `offset` query params to `GET /api/audit-logs` endpoint, composing with existing filters
- [x] 2.6 Update audit log list SQL query with LIMIT/OFFSET (applied after WHERE filters) and return wrapped response

## 3. Frontend: ASN Management Pagination and Search

- [x] 3.1 Update ASN list query in `ASNManagement.tsx` to pass `limit`/`offset` params
- [x] 3.2 Add `page` and `rowsPerPage` state, wire to TanStack Query key
- [x] 3.3 Add MUI `TablePagination` component below the ASN table
- [x] 3.4 Add search input field above the ASN table with debounced input
- [x] 3.5 Wire search value to query params and reset pagination on search change
- [x] 3.6 Handle loading state and empty results for paginated ASN list

## 4. Frontend: Router, Vault, and Audit Log Pagination

- [x] 4.1 Update router list query in `RouterManagement.tsx` to pass `limit`/`offset` params
- [x] 4.2 Add pagination state and MUI `TablePagination` to Router Management page
- [x] 4.3 Update vault list query in `VaultManagement.tsx` to pass `limit`/`offset` params
- [x] 4.4 Add pagination state and MUI `TablePagination` to Vault Management page
- [x] 4.5 Update audit log list query in `AuditLog.tsx` to pass `limit`/`offset` params alongside existing filters
- [x] 4.6 Add pagination state and MUI `TablePagination` to Audit Log page

## 5. Migration and Cleanup

- [x] 5.1 Remove any client-side data slicing logic now replaced by server-side pagination
- [x] 5.2 Verify all list endpoints return the wrapped response format consistently
- [x] 5.3 Verify pagination controls work correctly with filters (especially audit log)
- [x] 5.4 Run frontend type checks and fix any type errors from response format change