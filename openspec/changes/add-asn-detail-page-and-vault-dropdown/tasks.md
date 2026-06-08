## 1. Backend: ASN Status Endpoint

- [x] 1.1 Add `GET /api/asns/{asn_id}/status` route handler in `routes_asns.py`
- [x] 1.2 Query `sync_runs` for last successful fetch timestamp (`last_updated`)
- [x] 1.3 Query `prefixes` for RPKI status counts (`valid`, `not_found`, `rpki_only`)
- [x] 1.4 Query `prefix_history` for invalid count from most recent fetch cycle
- [x] 1.5 Parse `irr_sources` comma-separated strings and tally per-source counts
- [x] 1.6 Return aggregated status JSON with `last_updated`, `total_prefixes`, `rpki`, and `irr_sources`

## 2. Backend: Server-Side Pagination

- [x] 2.1 Add `limit` (default 50, max 500) and `offset` (default 0) query params to `GET /api/asns/{asn_id}/prefixes`
- [x] 2.2 Add `COUNT(*)` query to `/prefixes` endpoint and wrap response as `{items, total, limit, offset}`
- [x] 2.3 Add `COUNT(*)` query to `GET /api/asns/{asn_id}/history` and wrap response as `{items, total, limit, offset}`
- [x] 2.4 Validate `limit` and `offset` bounds (limit >= 1, offset >= 0)

## 3. Frontend: AS Detail Page

- [x] 3.1 Create `web/src/pages/ASNDetail.tsx` with page layout
- [x] 3.2 Add overview card section (ASN, AS-SET, IRR sources, max prefix lengths, naming formats, enabled status)
- [x] 3.3 Add status summary section (last updated, RPKI breakdown, IRR source counts) using `GET /api/asns/{asn_id}/status`
- [x] 3.4 Add paginated prefixes table with columns: prefix, origin ASN, IP version, RPKI status, IRR sources, last seen
- [x] 3.5 Implement client-side pagination controls for prefixes table using server-side `limit`/`offset`
- [x] 3.6 Add paginated history table with columns: action, prefix, origin ASN, IP version, IRR sources, RPKI status, timestamp
- [x] 3.7 Implement client-side pagination controls for history table using server-side `limit`/`offset`
- [x] 3.8 Add loading states, error alerts, and empty states for all data sections
- [x] 3.9 Add "Back to ASNs" navigation link

## 4. Frontend: ASN Management Navigation

- [x] 4.1 Add `onClick` handler to ASN table rows in `ASNManagement.tsx` to navigate to `/asns/{id}`
- [x] 4.2 Add hover styling (`cursor: pointer`) to ASN rows to indicate clickability
- [x] 4.3 Add `/asns/:asnId` route to `App.tsx` mapping to `ASNDetail` component

## 5. Frontend: Vault Router Dropdown

- [x] 5.1 Fetch routers list in `VaultManagement.tsx` add-credentials dialog using `useQuery(['routers'])`
- [x] 5.2 Replace Router ID `TextField` with MUI `<Select>` or `<Autocomplete>` showing `name (hostname)`
- [x] 5.3 Filter router options to exclude routers already present in vault entries
- [x] 5.4 Update vault table to display router `name` instead of raw `router_id`
- [x] 5.5 Update table column header from "Router ID" to "Router"
