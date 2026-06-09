## Why

The current web dashboard provides a flat list of ASNs with basic metadata but no way to drill into a specific ASN and see its current prefix status, RPKI/IRR breakdown, or paginated prefix list. Additionally, the vault credential creation dialog requires users to manually type a numeric router ID instead of selecting from a dropdown of available routers. Both gaps hurt usability and operational clarity.

## What Changes

- Add a new **AS Detail page** (`/asns/:asnId`) that displays:
  - ASN configuration overview (AS-SET, IRR sources, max prefix lengths, naming formats)
  - Current prefix update status: last updated time, RPKI breakdown (valid/invalid/not-found/rpki-only), and per-IRR-source prefix counts
  - Server-side paginated list of current prefixes with RPKI status and IRR source attribution
  - Server-side paginated prefix change history
- Add a new backend endpoint `GET /api/asns/{asn_id}/status` to aggregate RPKI counts, IRR source breakdown, and last-sync timestamp for an ASN.
- Add server-side pagination to the existing `GET /api/asns/{asn_id}/prefixes` endpoint (wrapped response with `items`, `total`, `limit`, `offset`).
- Wrap the existing `GET /api/asns/{asn_id}/history` endpoint response with pagination metadata (`total`).
- Make ASN rows on the ASN Management page clickable to navigate to the detail page.
- Replace the vault credential creation dialog's manual Router ID text field with an MUI `<Select>` dropdown populated from the routers list, filtering out routers that already have vault entries.
- Show router names (instead of raw IDs) in the vault credentials list table.

## Capabilities

### New Capabilities
- `asn-detail-page`: A dedicated dashboard page for viewing a single ASN's configuration, RPKI/IRR prefix status, paginated current prefixes, and paginated prefix history.
- `vault-credential-dropdown`: Improved vault credential creation UX with a router selection dropdown filtered by existing entries and displaying router names in the vault list.

### Modified Capabilities
- None. This change adds new UI pages and API endpoints without altering existing spec-level requirements.

## Impact

- **Backend**: New `GET /api/asns/{asn_id}/status` endpoint; pagination added to `/api/asns/{asn_id}/prefixes`; pagination metadata added to `/api/asns/{asn_id}/history`.
- **Frontend**: New `ASNDetail.tsx` page; route added to `App.tsx`; `ASNManagement.tsx` rows made clickable; `VaultManagement.tsx` dialog updated with router dropdown and column changes.
- **Database**: No schema changes required.
