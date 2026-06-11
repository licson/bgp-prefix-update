## Why

The ASN Management, Router Management, Vault Credentials, and Audit Log pages currently load all records from the backend in a single query. As the dataset grows (hundreds of ASNs, routers, vault entries, or thousands of audit log entries), page load times increase and the UI becomes sluggish. Adding server-side pagination and search will keep the interface responsive regardless of data volume.

## What Changes

- **Server-side pagination** for ASN Management, Router Management, Vault Credentials, and Audit Log list pages
  - Backend: Add `limit` and `offset` query parameters to list endpoints
  - Backend: Return wrapped responses with `items`, `total`, `limit`, `offset`
  - Frontend: Add MUI `TablePagination` component to each list page
  - Frontend: Wire pagination state to TanStack Query parameters
- **Search field on ASN Management page** — filter ASN records by ASN number or AS-SET name
  - Backend: Add `search` query parameter to the ASN list endpoint
  - Frontend: Add a search input above the ASN table
- **Consistent pagination UX** — all paginated tables should behave consistently (page size selector, page navigation, total count display)

## Capabilities

### New Capabilities
- `table-pagination`: Reusable server-side pagination pattern for all list views — standardised `limit`/`offset` query params, wrapped API response format (`{items, total, limit, offset}`), and consistent MUI `TablePagination` integration in the frontend.

### Modified Capabilities
- `web-dashboard`: Update requirements for ASN Management, Router Management, Vault Credentials, and Audit Log pages to use server-side pagination. Add search requirement to ASN Management.

## Impact

- **Backend**: `routes_asns.py`, `routes_routers.py`, `routes_vault.py`, `routes_audit.py` — add pagination params to list routes, return wrapped responses
- **Frontend**: `ASNManagement.tsx`, `RouterManagement.tsx`, `VaultManagement.tsx`, `AuditLog.tsx` — add pagination controls and search input
- **API contract**: List endpoints will return `{items, total, limit, offset}` instead of bare arrays (breaking change for any consumers relying on the old format)
- **No new dependencies**