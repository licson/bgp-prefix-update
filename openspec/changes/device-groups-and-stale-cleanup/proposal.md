## Why

Currently, every enabled ASN's prefix lists are pushed to every enabled router. This is inefficient for large networks where not all ASNs are needed on all devices. Additionally, when ASNs are removed from the system, their prefix lists remain as stale configuration on routers with no automated cleanup. Operators need visibility into which prefix lists are managed vs. stale, and the ability to target ASNs to specific routers or groups.

## What Changes

- **Device Groups**: Introduce device groups and ASN deploy targets. An ASN can target specific routers, specific device groups, or have no targets (deploy everywhere). Routers can belong to multiple groups.
- **Stale Prefix List Discovery & Cleanup**: SSH to routers to discover existing prefix lists matching the managed naming pattern, compare with the system's expected set, and remove stale ones. Discovery results are persisted to minimize router connections.
- **Router Detail Page**: New `/routers/:id` page showing router info (editable), group membership, managed/stale prefix list counts, and actions to scan, preview stale removal, force push, or remove stale prefix lists.
- **Auto-Cleanup on Push**: All config pushes (scheduled, force-update, single-ASN push) automatically include stale prefix list removal in a single SSH session.
- **Backend APIs**: New CRUD APIs for device groups, ASN deploy targets, router updates, prefix list scanning, and stale removal.

## Capabilities

### New Capabilities

- `device-group-targeting`: Device groups for routers and ASN deploy targets (routers, groups, or all).
- `stale-prefix-cleanup`: Live discovery of prefix lists from routers, comparison with expected managed sets, and generation of removal commands.
- `router-detail-management`: Router detail page with editing, scan actions, stale removal preview, and manual cleanup triggers.

### Modified Capabilities

- `router-deploy`: Push cycle must filter ASNs per router based on deploy targets. Must discover stale prefix lists during push and include removal commands. Must support new background tasks for router scanning and stale removal.
- `config-generation`: Must support generating stale prefix list removal config blocks for IOS XR, JunOS, and EOS.
- `web-dashboard`: Must provide new Device Groups management page, Router Detail page, and update ASN create/edit dialog with deploy target selection.

## Impact

- **Database**: New tables `device_groups`, `router_group_members`, `asn_deploy_targets`, `router_prefix_list_scans`.
- **Backend**: Updates to `sync_runner.py`, `router/deployer.py`, `config/generator.py`, and new routes in `routes_routers.py`, `routes_asns.py`, plus new `routes_device_groups.py`.
- **Frontend**: New pages `DeviceGroups.tsx`, `RouterDetail.tsx`, updates to `ASNManagement.tsx`, `RouterManagement.tsx`, `App.tsx`, `Layout.tsx`.
- **Migrations**: Alembic migration for new tables and indexes.
