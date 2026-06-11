## 1. Runner Notification Audit

- [x] 1.1 List all background runners and confirm notification coverage:
  - `routes_exclusions.py`: `_run_fetch_cycle_bg`, `_run_push_cycle_bg`, `_run_bogon_sync_bg`
  - `routes_routers.py`: `_run_force_update_bg`, `_run_router_scan_bg`, `_run_remove_stale_bg`
  - `routes_asns.py`: `_run_single_asn_fetch_bg`, `_run_single_asn_push_bg`
  - `routes_settings.py`: `_run_audit_log_cleanup_bg`

## 2. Add Failure Notifications to Runners

- [x] 2.1 In `_run_fetch_cycle_bg` (`routes_exclusions.py`), add `NotificationService.create("error", f"Fetch cycle failed: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.2 In `_run_push_cycle_bg` (`routes_exclusions.py`), add `NotificationService.create("error", f"Push cycle failed: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.3 In `_run_bogon_sync_bg` (`routes_exclusions.py`), add `NotificationService.create("error", f"Bogon sync failed: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.4 In `_run_audit_log_cleanup_bg` (`routes_settings.py`), add `NotificationService.create("error", f"Audit log cleanup failed: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.5 In `_run_force_update_bg` (`routes_routers.py`), add `NotificationService.create("error", f"Force update failed for router {router_id}: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.6 In `_run_router_scan_bg` (`routes_routers.py`), add `NotificationService.create("error", f"Router scan failed for router {router_id}: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.7 In `_run_remove_stale_bg` (`routes_routers.py`), add `NotificationService.create("error", f"Stale prefix removal failed for router {router_id}: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.8 In `_run_single_asn_fetch_bg` (`routes_asns.py`), add `NotificationService.create("error", f"ASN fetch failed for AS{asn_number}: {error_msg}")` in the `except` block after `task_manager.fail_task`
- [x] 2.9 In `_run_single_asn_push_bg` (`routes_asns.py`), add `NotificationService.create("error", f"ASN push failed for AS{asn_number}: {error_msg}")` in the `except` block after `task_manager.fail_task`

## 3. Clean Up Scheduler Wrappers

- [x] 3.1 In `SchedulerManager._bogon_sync_job` (`scheduler/manager.py`), remove the `except` block's `NotificationService.create` call (dead code; runner now handles it)
- [x] 3.2 In `SchedulerManager._audit_log_cleanup_job` (`scheduler/manager.py`), remove the `except` block's notification code if present (dead code; runner now handles it)
- [x] 3.3 Verify `SchedulerManager._run_job` still correctly creates failure notifications for scheduled `fetch` and `push` (no change needed)

## 4. Verification

- [x] 4.1 Build and start stack with `docker compose up -d --build daemon`
- [ ] 4.2 Trigger a manual fetch cycle that is forced to fail (e.g., temporarily break the IRR fetcher config) and verify a notification appears in the Notification Panel
- [ ] 4.3 Trigger a force update on a router with bad credentials and verify the notification message includes the router name and error
- [ ] 4.4 Verify successful tasks do NOT create notifications
- [ ] 4.5 Review `notifications` table directly in PostgreSQL to confirm error rows are created with correct `notif_type` and message content
