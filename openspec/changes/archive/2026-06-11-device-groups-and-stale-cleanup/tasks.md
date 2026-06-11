## 1. Database Schema & Migrations

- [x] 1.1 Create Alembic migration for `device_groups`, `router_group_members`, `asn_deploy_targets`, and `router_prefix_list_scans` tables
- [x] 1.2 Add SQLAlchemy models `DeviceGroup`, `RouterGroupMember`, `ASNDeployTarget`, and `RouterPrefixListScan` to `db/tables.py`
- [x] 1.3 Add database indexes for `asn_deploy_targets (target_type, target_id)` and `router_group_members (router_id, group_id)`

## 2. Backend: Device Groups API

- [x] 2.1 Create `routes_device_groups.py` with CRUD endpoints: `GET/POST /api/device-groups`, `PUT/DELETE /api/device-groups/{id}`
- [x] 2.2 Add router membership endpoints: `POST/DELETE /api/device-groups/{id}/routers/{router_id}`
- [x] 2.3 Register device group routes in `main.py` lifespan
- [x] 2.4 Add audit logging for device group create/update/delete and membership changes

## 3. Backend: ASN Deploy Targets

- [x] 3.1 Add deploy target endpoints to `routes_asns.py`: `GET /api/asns/{id}/targets`, `PUT /api/asns/{id}/targets`
- [x] 3.2 Update `ASNCreate` and `ASNUpdate` Pydantic models to optionally accept deploy targets
- [x] 3.3 Implement helper function `get_asns_for_router(conn, router_id)` that resolves deploy targets and group memberships
- [x] 3.4 Update `routes_asns.py` `_run_single_asn_push_bg` to push only to targeted routers

## 4. Backend: Stale Prefix List Discovery & Removal

- [x] 4.1 Add platform-specific discovery commands and parsing regexes to `router/deployer.py`
- [x] 4.2 Implement `RouterDeployer.discover_prefix_lists()` that SSHs, runs show command, and returns names
- [x] 4.3 Implement `RouterDeployer.push_config_with_cleanup()` that discovers stale names, prepends removal, and pushes in one session
- [x] 4.4 Implement helper `compute_expected_prefix_list_names(asn_configs)` that generates v4+v6 names for a router's ASNs
- [x] 4.5 Add platform-specific stale removal config generation to `config/generator.py`

## 5. Backend: Sync Runner & Push Cycle Updates

- [x] 5.1 Update `sync_runner.py` `run_push_cycle()` to filter ASNs per router using `get_asns_for_router()`
- [x] 5.2 Update `sync_runner.py` `run_push_cycle()` to use `push_config_with_cleanup()` for each router
- [x] 5.3 Update `sync_runner.py` `push_single_router()` to use `push_config_with_cleanup()`
- [x] 5.4 Update `routes_routers.py` `_build_router_config()` to filter ASNs by deploy targets
- [x] 5.5 Add `PUT /api/routers/{id}` endpoint for updating router name and hostname

## 6. Backend: Router Detail Scan & Stale Removal Tasks

- [x] 6.1 Create background task function `_run_router_scan_bg()` that calls `discover_prefix_lists()` and upserts `router_prefix_list_scans`
- [x] 6.2 Create endpoint `POST /api/routers/{id}/scan` that triggers the scan task
- [x] 6.3 Create background task function `_run_remove_stale_bg()` that pushes only stale removal commands
- [x] 6.4 Create endpoint `POST /api/routers/{id}/remove-stale` that triggers removal after validation
- [x] 6.5 Add stale removal preview endpoint `GET /api/routers/{id}/stale-preview` that returns removal commands without executing
- [x] 6.6 Update `routes_routers.py` `force_update` to use `push_config_with_cleanup()`

## 7. Frontend: Device Groups Page

- [x] 7.1 Create `web/src/pages/DeviceGroups.tsx` with table listing all groups
- [x] 7.2 Add create/edit dialog for device groups (name, description)
- [x] 7.3 Add router membership management within group edit dialog (dual-list or multi-select)
- [x] 7.4 Add route `/device-groups` to `App.tsx` and nav item to `Layout.tsx`

## 8. Frontend: ASN Management Updates

- [x] 8.1 Update `ASNManagement.tsx` create/edit dialog with "Deploy to all routers" toggle
- [x] 8.2 Implement dual-list picker for routers and groups when toggle is off
- [x] 8.3 Call `PUT /api/asns/{id}/targets` when saving targets
- [x] 8.4 Display deploy target indicator in ASN table (e.g., "All routers" or "Custom targets")

## 9. Frontend: Router Detail Page

- [x] 9.1 Create `web/src/pages/RouterDetail.tsx` with router metadata display and edit form
- [x] 9.2 Display managed count (computed from DB) and stale count (from scan record)
- [x] 9.3 Implement "Scan Device" button that triggers `POST /api/routers/{id}/scan` and subscribes to task progress
- [x] 9.4 Implement "Preview Config" button reusing `ConfigPreviewDialog`
- [x] 9.5 Implement "Remove Stale" button with preview dialog showing removal commands
- [x] 9.6 Implement "Force Push" button reusing existing force update mutation
- [x] 9.7 Add route `/routers/:id` to `App.tsx`
- [x] 9.8 Update `RouterManagement.tsx` to link rows to detail page

## 10. Frontend: Router Management Updates

- [x] 10.1 Update `RouterManagement.tsx` router rows to be clickable (navigate to detail)
- [x] 10.2 Remove inline force-update/delete actions from table (keep on detail page) or keep them as quick actions
- [x] 10.3 Add group membership display in router table

## 11. Integration & Testing

- [x] 11.1 Verify `docker compose up -d --build daemon` works after all changes
- [ ] 11.2 Test device groups CRUD via UI (requires manual login)
- [ ] 11.3 Test ASN deploy targets (all routers vs specific targets)
- [ ] 11.4 Test config preview respects deploy targets
- [ ] 11.5 Test router scan task populates scan record
- [ ] 11.6 Test stale removal preview and execution
- [ ] 11.7 Test scheduled push includes stale removal
- [ ] 11.8 Verify backward compatibility: ASNs with no targets still push to all routers
