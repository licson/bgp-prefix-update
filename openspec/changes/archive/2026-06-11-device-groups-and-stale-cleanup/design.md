## Context

The IRR/RPKI Router Sync Daemon currently pushes every enabled ASN's prefix lists to every enabled router. There is no mechanism to selectively deploy ASNs to subsets of routers. When ASNs are deleted from the system, their prefix lists persist on routers as stale configuration. The system also lacks per-router detail views for editing metadata, inspecting prefix list state, or performing targeted cleanup.

This change introduces device groups for selective ASN deployment, live stale prefix list discovery and removal, and a router detail page for operational visibility and control.

## Goals / Non-Goals

**Goals:**
- Allow ASNs to be targeted to specific routers, device groups, or all routers (backward compatible).
- Support many-to-many relationships between routers and device groups.
- Discover prefix lists from routers via SSH and persist results to minimize repeated connections.
- Automatically include stale prefix list removal commands in every config push.
- Provide a router detail page with editing, scanning, stale removal preview, and manual cleanup actions.
- Generate platform-specific removal commands for Cisco IOS XR, Juniper JunOS, and Arista EOS.

**Non-Goals:**
- Real-time synchronization of router config state (scan is on-demand or post-push).
- Support for custom naming formats in stale detection (assumes default `AS[0-9]+-PO` pattern).
- Individual stale prefix list removal (always bulk removal of all stale lists).
- Discovery of non-managed prefix lists that do not match the system's naming pattern.

## Decisions

### Decision: Polymorphic ASN Deploy Targets
**Choice**: Use a single `asn_deploy_targets` table with `target_type` (`router` | `group`) and `target_id` instead of separate junction tables.
**Rationale**: Simpler schema and query logic. A router resolves its ASNs by checking direct targets and group memberships in one query path.
**Alternative considered**: Separate `asn_router_targets` and `asn_group_targets` tables. Rejected because it duplicates the same query pattern and requires two indexes.

### Decision: Expected Prefix List Names Include Both v4 and v6
**Choice**: The "managed" set for a router includes both IPv4 and IPv6 prefix list names for every ASN targeting that router, regardless of whether the ASN actually has prefixes of that version.
**Rationale**: The existing Jinja2 templates always emit `no` / `delete` commands for both names before conditionally re-creating them. Treating both names as managed ensures consistency with the generated config and prevents false-positive stale detection.

### Decision: Stale Discovery in Same SSH Session as Push
**Choice**: Each router's push opens one SSH session, runs the discovery show command, parses output, computes stale names, prepends removal commands to the generated config, and pushes everything together.
**Rationale**: Atomic-ish operation. Avoids the window between discovery and push where state could change, and avoids doubling SSH connection load.
**Alternative considered**: Separate discovery phase before push. Rejected because it requires two connections per router and complicates error handling.

### Decision: Persist Scan Results in `router_prefix_list_scans`
**Choice**: Store the last scan result per router in a dedicated table (`managed_count`, `stale_count`, `stale_names` JSON, `scanned_at`).
**Rationale**: Routers are production devices; minimizing SSH connections is a priority. The detail page loads instantly from the database. A new scan overwrites the previous result.
**Alternative considered**: Cache in Redis or fetch live on every page load. Rejected to keep infrastructure simple and respect router load.

### Decision: Dual-List UI for Deploy Targets with "All Routers" Toggle
**Choice**: The ASN create/edit dialog uses a toggle switch "Deploy to all routers (default)". When off, a dual-list picker appears with routers on the left and groups on the right, or a unified available/selected list.
**Rationale**: Makes the backward-compatible default explicit and easy. The dual list is a familiar pattern for multi-select with many items.

### Decision: Stale Detection Regex Per Platform
**Choice**: Use the user's tested commands and platform-specific regexes to extract prefix list names from show command output.
**Rationale**: The commands have been validated in production. The default naming format `AS[0-9]+-PO` is universal in this environment.

## Risks / Trade-offs

- **[Risk] SSH show commands may produce unexpected output on different OS versions** → **Mitigation**: Parse defensively using regex; if parsing fails, log error and skip stale removal for that router (do not fail the whole push).
- **[Risk] Large number of stale prefix lists could make removal config block very large** → **Mitigation**: Removal commands are simple one-liners per name; even hundreds of stale lists is a small config block. If it becomes an issue, batch removal into chunks.
- **[Risk] Device groups add query complexity to the push cycle** → **Mitigation**: Load all targets and memberships into memory at push start; filtering is done in Python with small data sets (tens to hundreds of routers/ASNs).
- **[Risk] Scan task failing repeatedly could leave stale counts outdated** → **Mitigation**: Show `scanned_at` timestamp on detail page; display error message if last scan failed; allow manual re-scan.

## Migration Plan

1. Run Alembic migration to create new tables (`device_groups`, `router_group_members`, `asn_deploy_targets`, `router_prefix_list_scans`).
2. Deploy backend and frontend code changes.
3. Existing ASNs will have no deploy targets → backward-compatible behavior (deploy to all routers).
4. Operators can gradually create device groups and assign ASNs to targets.
5. Existing router prefix lists remain untouched until the next push cycle triggers stale cleanup.

## Open Questions

- Should the scan task run automatically after every push, or only on manual trigger? (Leaning: manual trigger + optional post-push auto-scan.)
