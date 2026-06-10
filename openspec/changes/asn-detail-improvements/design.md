## Context

The ASN detail page at `/asns/:asnId` displays ASN configuration (AS-SET, IRR sources, max prefix lengths) as read-only text. The page already has a well-structured layout with overview card, prefix status summary, prefix table, and history table. Fetch and push operations are only available globally from the Schedule page.

## Goals / Non-Goals

**Goals:**
- Make ASN configuration fields editable inline on the detail page (AS-SET, IRR source overrides, max prefix lengths, naming format, enabled status)
- Add per-ASN force fetch button that triggers a single-ASN fetch cycle
- Add per-ASN force push button that generates and pushes config for this ASN only
- Sort the prefix list by IP version (IPv4 first), then natural sort of prefix ascending

**Non-Goals:**
- No changes to the add-ASN flow (still done from ASN Management page)
- No changes to global fetch/push on the Schedule page
- No bulk operations across multiple ASNs

## Decisions

1. **Inline editing via PUT endpoint** — The existing `PUT /api/asns/{id}` already accepts ASN config fields. The frontend will switch from view-mode text to editable inputs (text fields for AS-SET/naming, select for IRR sources, number inputs for max prefix lengths, toggle for enabled). Save triggers the existing PUT mutation.
2. **Per-ASN fetch reuses the fetch pipeline** — `POST /api/asns/{id}/fetch` runs the IRR/RPKI fetch, merge, filter, and aggregate steps for a single ASN only (scoped by `asn_id`), reusing internal fetch components with a filter param.
3. **Per-ASN push reuses the push pipeline** — `POST /api/asns/{id}/push` generates config and pushes for this ASN's prefixes only, reusing the config generation and SSH push functions scoped to a single ASN.
4. **Both use background task pattern** — Both endpoints create a `background_tasks` row and run via `asyncio.create_task()`, with progress streamed via SSE, matching the existing pattern for global fetch/push.
5. **Prefix sorting via SQL** — Add `ORDER BY ip_version ASC, prefix ASC` to the prefix list query. IP version 4 comes before 6. For prefix sorting, PostgreSQL's inet/cidr type supports natural ordering within the same IP version.

## Risks / Trade-offs

- **[Single-ASN fetch performance]** Fetching a single ASN still establishes TCP connections to all IRR databases. *Mitigation: This is the same cost as global fetch for that ASN. Acceptable for occasional use.*
- **[Single-ASN push semantics]** If router configs include all ASNs, scoping a push to one ASN may be misleading. *Mitigation: The push should generate config for only the changed ASN's prefixes and push it.*