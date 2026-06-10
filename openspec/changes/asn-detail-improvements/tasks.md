## 1. Backend: Inline ASN Editing

- [ ] 1.1 Add `PUT /api/asns/{asn_id}` endpoint if not already existing, accepting ASN config fields (as_set, irr_source_overrides, max_prefix_length_v4, max_prefix_length_v6, naming_format, enabled)
- [ ] 1.2 Ensure the PUT endpoint validates max prefix lengths (min /max for IPv4 and IPv6)
- [ ] 1.3 Add audit logging to the ASN configuration update

## 2. Backend: Per-ASN Fetch and Push

- [ ] 2.1 Add `POST /api/asns/{asn_id}/fetch` endpoint that creates a background task scoped to a single ASN
- [ ] 2.2 Implement single-ASN fetch logic that runs IRR/RPKI queries, merge, filter, and aggregate for one ASN
- [ ] 2.3 Add `POST /api/asns/{asn_id}/push` endpoint that creates a background task for single-ASN config generation and push
- [ ] 2.4 Implement single-ASN push logic that generates config for only this ASN's prefixes and pushes to routers
- [ ] 2.5 Add duplicate task prevention for per-ASN operations (per ASN, per operation type)

## 3. Backend: Prefix List Sorting

- [ ] 3.1 Update the prefix list SQL query in `GET /api/asns/{asn_id}/prefixes` to add `ORDER BY ip_version ASC, prefix ASC`

## 4. Frontend: Inline Editing on ASN Detail Page

- [ ] 4.1 Add edit/view mode toggle to the overview card on ASNDetail.tsx
- [ ] 4.2 Implement editable inputs for each config field (text for AS-SET/naming, number for max prefix lengths, toggle for enabled)
- [ ] 4.3 Add Save/Cancel buttons in edit mode
- [ ] 4.4 Wire Save to PUT mutation and invalidate query cache on success
- [ ] 4.5 Hide edit controls for viewer role users

## 5. Frontend: Per-ASN Action Buttons

- [ ] 5.1 Add "Fetch Now" button to ASN detail page with loading/disabled state
- [ ] 5.2 Wire "Fetch Now" to POST /api/asns/{id}/fetch and subscribe to task SSE for progress
- [ ] 5.3 Add "Push Now" button to ASN detail page with loading/disabled state
- [ ] 5.4 Wire "Push Now" to POST /api/asns/{id}/push and subscribe to task SSE for progress
- [ ] 5.5 Add task-aware state to prevent duplicate triggers per ASN per operation type

## 6. Verification

- [ ] 6.1 Verify prefix list is sorted by IP version then natural sort on the ASN detail page
- [ ] 6.2 Verify inline editing saves correctly and shows updated values
- [ ] 6.3 Verify per-ASN fetch triggers and shows progress
- [ ] 6.4 Verify per-ASN push triggers and shows progress
- [ ] 6.5 Verify viewers cannot see edit controls or action buttons