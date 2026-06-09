## Context

The current web dashboard has an ASN Management page that shows a flat table of tracked ASNs with no drill-down capability. Operators cannot view a single ASN's current prefix list, RPKI/IRR status breakdown, or prefix change history without navigating to the separate (and limited) Diff Viewer. Additionally, the vault credential creation UI requires manually typing a numeric router ID, which is error-prone and user-unfriendly.

The backend already stores all necessary data: per-prefix `rpki_status`, `irr_sources` (comma-separated), `is_rpki_only`, `first_seen`/`last_seen`, and `sync_runs` for global fetch timestamps. The `/api/asns/{asn_id}/prefixes` and `/api/asns/{asn_id}/history` endpoints exist but lack pagination metadata. No aggregated status endpoint exists.

## Goals / Non-Goals

**Goals:**
- Provide a single-page AS Detail view with configuration, status, prefixes, and history.
- Enable server-side pagination for prefix lists that can grow to thousands of rows.
- Aggregate RPKI and IRR source counts on the backend to avoid large frontend data processing.
- Improve vault credential UX with a router dropdown that prevents duplicate entries.

**Non-Goals:**
- Adding per-ASN last-sync timestamps to the database schema (using global `sync_runs` is acceptable).
- Creating a shared pagination utility/dependency for all endpoints (only modify the two ASN endpoints).
- Changing how IRR sources are stored (continue using comma-separated text; parse for counts).
- Modifying the Diff Viewer page or its route.

## Decisions

### 1. New `GET /api/asns/{asn_id}/status` endpoint
**Rationale**: The frontend needs aggregated counts (RPKI by status, IRR by source, last updated). Fetching all prefixes and computing counts client-side would be inefficient for ASNs with thousands of prefixes. A dedicated aggregation endpoint keeps the frontend simple and performant.

**Approach**: Three SQL queries:
1. `SELECT completed_at FROM sync_runs WHERE sync_type='fetch' AND status IN ('success','partial') ORDER BY started_at DESC LIMIT 1` for `last_updated`.
2. `SELECT rpki_status, COUNT(*) FROM prefixes WHERE asn_id=$1 GROUP BY rpki_status` for RPKI counts.
3. `SELECT COUNT(*) FROM prefix_history WHERE asn_id=$1 AND action='dropped' AND rpki_status='Invalid' AND sync_run_id=(latest fetch run)` for invalid count.
4. Parse `irr_sources` comma-separated strings from all prefixes for the ASN and tally counts per source.

**Alternative considered**: Computing counts in the frontend after fetching all prefixes. Rejected because it requires loading the entire prefix set into memory.

### 2. Wrapped pagination response for `/prefixes` and `/history`
**Rationale**: The current endpoints return raw arrays. To support MUI `<TablePagination>` or custom pagination controls, the frontend needs `total` to compute page count.

**Approach**: Change response shape from `Array` to `{ items: Array, total: int, limit: int, offset: int }`. This is a **BREAKING** API change for these two endpoints, but they are only consumed by the UI (which we will update simultaneously).

**Alternative considered**: Adding `X-Total-Count` header. Rejected because it complicates TanStack Query caching and is less idiomatic for this codebase.

### 3. Router dropdown filters existing vault entries
**Rationale**: The `vault_entries` table has a `UNIQUE` constraint on `router_id`, so the backend will reject duplicates. Filtering in the UI prevents the user from hitting an error.

**Approach**: Fetch both `['vault']` and `['routers']` in the dialog. Compute `availableRouters = routers.filter(r => !vault.some(v => v.router_id === r.id))`.

**Alternative considered**: Showing all routers and displaying an error after submission. Rejected because proactive filtering is a better UX.

### 4. Route structure: `/asns/:asnId` for detail, keep `/asns/:asnId/diff` separate
**Rationale**: The user explicitly requested to keep the diff viewer separate. Using the database `id` (not the ASN number) in the URL is consistent with existing API patterns.

**Approach**: Add `<Route path="/asns/:asnId" element={<ASNDetail />} />` above the existing diff route in `App.tsx`. The existing diff route at `/asns/:asnId/diff` remains unchanged.

## Risks / Trade-offs

| Risk | Mitigation |
|---|---|
| **Breaking change** to `/prefixes` and `/history` response shapes | Both endpoints are only consumed by the React SPA. We update frontend and backend together in the same change. |
| **Performance of IRR source counting** on the status endpoint for ASNs with 10k+ prefixes | Parsing comma-separated strings in Python is O(n) and fast. If it becomes a bottleneck, a materialized view or trigger-based counter table can be added later. |
| **Invalid RPKI count may be stale** if the last fetch had no drops | The count will be 0, which is correct. It reflects the most recent fetch cycle only. |
| **MUI `<Select>` may not scale** if there are hundreds of routers | Use `<Autocomplete>` instead of `<Select>` if router count exceeds ~50. For now, `<Select>` is simpler and sufficient. |

## Migration Plan

No database migration required. The change is purely additive (new endpoint + response shape change on UI-only endpoints).

Deployment order:
1. Deploy backend with new `/status` endpoint and pagination changes.
2. Deploy rebuilt frontend (the SPA is served from the backend container).

Rollback: Revert the commit and rebuild. The old frontend expects raw arrays from `/prefixes` and `/history`, so rolling back the backend without the frontend would break the detail page. Rolling back both together is safe.

## Open Questions

- None. All design decisions were resolved during exploration.
