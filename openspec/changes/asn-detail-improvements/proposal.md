## Why

The ASN detail page is currently read-only for configuration fields — users must navigate elsewhere or use the API to modify AS Set, IRR sources, or max prefix lengths. Operators also lack the ability to trigger per-ASN fetch or push operations directly from the detail page, and the prefix list is unsorted, making manual review harder.

## What Changes

- **Inline ASN configuration editing** on the detail page — allow users to modify AS Set, IRR source overrides, max prefix lengths (v4/v6), naming format, and enabled status directly on the `/asns/:asnId` page
- **Per-ASN force fetch button** — trigger a fetch cycle for a single ASN only, with progress feedback via the existing background task / SSE pattern
- **Per-ASN force push button** — generate and push config for just this ASN's prefixes
- **Prefix list sorting** — sort prefixes by IP version (v4 first), then by natural sort of the prefix in ascending order

## Capabilities

### New Capabilities
- `asn-detail-editing`: Inline configuration editing on the ASN detail page
- `per-asn-fetch-push`: Trigger fetch or push operations scoped to a single ASN

### Modified Capabilities
- `web-dashboard`: Update AS Detail Page requirement to include configuration editing, per-ASN actions, and sorted prefix list

## Impact

- **Backend**: Add `PUT /api/asns/{id}/config` endpoint (or extend existing PUT); add `POST /api/asns/{id}/fetch`, `POST /api/asns/{id}/push` endpoints; update prefix list query to include ORDER BY
- **Frontend**: `ASNDetail.tsx` — add editable fields with save/cancel, add action buttons for fetch/push, add sorting logic to prefix table
- **Database**: No schema changes needed (ASN config fields already exist in the `asns` table)