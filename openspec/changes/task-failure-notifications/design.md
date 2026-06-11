## Context

The backend has multiple background task runners (`_run_*_bg` functions) across `routes_exclusions.py`, `routes_routers.py`, `routes_asns.py`, and `routes_settings.py`. The scheduler in `scheduler/manager.py` wraps some of these. Currently:
- Manual tasks trigger SSE streams that the frontend subscribes to; on failure, the frontend shows a snackbar. If the user refreshes or is away, the failure is gone from the UI.
- Scheduled tasks run without a frontend subscriber. Some scheduled wrappers create DB notifications on failure; others do not.
- There is no unified guarantee that every task failure produces a durable notification.

## Goals / Non-Goals

**Goals:**
- Every background task failure creates a `notifications` table row with an explicit, contextual error message
- Remove duplicate or dead notification code from scheduler wrappers
- Notifications are visible in the Notification Panel regardless of user online status

**Non-Goals:**
- Do NOT notify on success (avoids spam)
- Do NOT change the SSE/snackbar behavior for manual tasks (that stays as-is)
- Do NOT change the task manager API

## Decisions

- **Explicit messages in each runner**: Rather than a generic hook in `TaskManager.fail_task`, we add `NotificationService.create()` calls directly in each runner's `except` block. This allows rich context (e.g., router name, ASN number) that the generic task manager doesn't have.
- **Clean up scheduler wrappers**: `_bogon_sync_job` and `_audit_log_cleanup_job` currently have `except` blocks that create notifications, but the underlying runners (`_run_bogon_sync_bg`, `_run_audit_log_cleanup_bg`) swallow exceptions internally. This means the scheduler `except` blocks are dead code. We will move notification creation into the runners and remove the dead code from the scheduler.

## Risks / Trade-offs

- **[Risk]** Adding `NotificationService` imports in many runner files increases coupling → **Mitigation**: The coupling is acceptable; notifications are a cross-cutting concern and the service is already imported in `sync_runner.py` and `scheduler/manager.py`.
- **[Risk]** Message length or content may expose internal details → **Mitigation**: Messages use `str(e)` from caught exceptions, which are already user-facing error strings in most cases. No stack traces are included.

## Migration Plan

1. Add `NotificationService.create("error", ...)` to every `_run_*_bg` exception handler
2. Remove redundant notification code from `SchedulerManager._bogon_sync_job` and `_audit_log_cleanup_job`
3. Verify scheduled `fetch`/`push` wrappers (`_run_job`) already handle failures correctly
4. Test by triggering a manual task that is forced to fail and checking the Notification Panel

## Open Questions

- None identified at this time.
