## Context

The frontend currently loads all records for ASN Management, Router Management, Vault Credentials, and Audit Log pages in a single backend query. The ASN detail page already implements server-side pagination for prefixes and history using `limit`/`offset` query params and a `{items, total, limit, offset}` response envelope. This design extends that proven pattern to the remaining list views and adds a search field to ASN Management.

## Goals / Non-Goals

**Goals:**
- Add `limit`/`offset` query params to `GET /api/asns`, `GET /api/routers`, `GET /api/vault`, and `GET /api/audit-logs`
- Return paginated responses using the existing `{items, total, limit, offset}` envelope
- Add MUI `TablePagination` to ASN Management, Router Management, Vault Management, and Audit Log pages
- Add a search input to ASN Management that filters by ASN number or AS-SET name via a `search` query param
- Default page size of 25, configurable via the page size selector

**Non-Goals:**
- No sorting support (beyond what exists)
- No server-side filtering on Router Management or Vault pages
- No changes to the ASN detail page's existing pagination
- No changes to the notification panel or task list pagination

## Decisions

1. **Reuse existing limit/offset pattern** — The ASN detail endpoints already use `limit`/`offset` with `{items, total, limit, offset}`. Consistency reduces cognitive load and allows a shared frontend pagination helper.
2. **Default page size 25** — Matches common UI conventions. Users can adjust via the `TablePagination` rows-per-page selector (options: 10, 25, 50, 100).
3. **Search implemented as backend ILIKE** — `WHERE asn::text ILIKE $1 OR as_set ILIKE $1` with a `%search%` pattern. Simple and effective for the expected data volume (hundreds of ASNs, not millions).
4. **Frontend state in TanStack Query** — The `page` and `rowsPerPage` state drives the query key (via `limit`/`offset`), so React Query handles caching and refetching naturally. No need for additional state management.
5. **Audit Log defaults** — Default sort by `created_at DESC` with pagination. Filters (username, action, date range) remain as query params alongside `limit`/`offset`.

## Risks / Trade-offs

- **[Breaking API change]** List endpoints currently return bare arrays. Switching to `{items, total, limit, offset}` breaks any external consumers. *Mitigation: No documented external API consumers exist; the frontend is the only client.*
- **[Search performance]** ILIKE on `asn::text` prevents index usage. *Mitigation: ASN table size is expected to stay under 10k rows where a sequential scan is acceptable. Can add a PostgreSQL index on `asn` if needed.*
- **[Pagination + filter coupling]** Audit Log filters (username, action, date range) must compose correctly with `limit`/`offset`. *Mitigation: Filters are applied in the WHERE clause before the LIMIT/OFFSET, so `total` accurately reflects the filtered count.*