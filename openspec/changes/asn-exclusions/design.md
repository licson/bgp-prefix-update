## Context

The current exclusion system has a single table `custom_exclusions` storing IP prefix entries. Bogon prefixes are stored separately in `bogon_prefixes`. During the prefix merge/filter step, entries matching either list are dropped. There is no concept of ASN-level exclusion.

## Goals / Non-Goals

**Goals:**
- Add an `asn_exclusions` table for ASN-level exclusion entries
- Extend the exclusion API with `GET/POST/DELETE /api/exclusions/asns`
- Update the prefix merge/filter step to drop prefixes whose origin ASN is in the exclusion list
- Update Exclusions page UI with an ASN tab alongside the existing Prefix tab

**Non-Goals:**
- No changes to bogon sync
- No exclusion of ASNs from IRR queries (ASNs are still queried; only their prefixes are excluded from output)

## Decisions

1. **Separate table over single polymorphic table** — A dedicated `asn_exclusions` table with `asn, added_by, added_at` is cleaner than adding a type discriminator to `custom_exclusions`.
2. **Filter applied in prefix-merge step** — The ASN exclusion check is added to the same stage where custom exclusions and bogons are filtered out, ensuring consistent behavior.
3. **Frontend: tabbed UI** — The Exclusions page already has distinct sections for custom exclusions and bogons. Adding an "ASN Exclusions" tab is consistent with this layout.
4. **No need to re-fetch excluded ASNs** — ASN exclusions only affect the output of the merge/filter step, not IRR querying. This avoids complexity of partial fetch cycles.

## Risks / Trade-offs

- **[Filter performance]** Adding an ASN exclusion check to the filter step adds one more query per prefix. *Mitigation: Load the excluded ASN list once at the start of the filter step and check against an in-memory set.*