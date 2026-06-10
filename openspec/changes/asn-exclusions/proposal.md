## Why

The exclusion list currently only supports IP prefix entries. Network operators often want to exclude an entire ASN's prefixes — for example, to avoid expanding a specific org's routes in AS-SET expansion while still tracking them. Adding ASN-level exclusions reduces manual effort and keeps the exclusion list concise.

## What Changes

- **ASN-level exclusions** — allow adding an ASN (e.g., `AS64500`) to the exclusion list alongside IP prefix entries
- **Excluded ASN prefixes are fetched but excluded from AS-SET expansion** — when an ASN is excluded, its prefixes are still fetched for monitoring/presentation but are filtered out during AS-SET member expansion so they don't appear in the generated prefix lists
- **Exclusion UI update** — add an "ASN" tab or toggle alongside the existing "Prefix" tab on the Exclusions page
- **New `asn_exclusions` database table** — stores `asn` and `added_by`/`added_at` metadata

## Capabilities

### New Capabilities
- `asn-exclusions`: ASN-level exclusion management with impact on AS-SET expansion

### Modified Capabilities
- `prefix-merge-filter`: Update exclusion filtering logic to also check ASN exclusions during prefix merge/filter step
- `web-dashboard`: Update Exclusion List Management requirement to support ASN entries

## Impact

- **Database**: New `asn_exclusions` table (asn bigint, added_by text, added_at timestamptz)
- **Backend**: New `GET/POST/DELETE /api/exclusions/asns` endpoints; update prefix merge/filter logic in fetch pipeline to exclude prefixes whose origin ASN is in the exclusion list
- **Frontend**: `Exclusions.tsx` — add ASN tab/input alongside prefix tab, style consistent with existing exclusions UI