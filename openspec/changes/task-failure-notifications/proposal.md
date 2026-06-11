## Why

Background tasks (fetch, push, force update, bogon sync, router scan, stale removal, single-ASN operations, audit log cleanup) currently do not consistently create durable notifications on failure. Scheduled tasks run without a user watching the SSE stream, so failures can go unnoticed. Manual tasks triggered from the UI show ephemeral snackbars, but if the user misses them or refreshes the page, the failure record is lost from the UI.

## What Changes

- Add explicit `NotificationService.create("error", ...)` calls in the exception handlers of **every** background task runner
- Remove redundant/dead notification code from scheduler wrappers to avoid duplicates
- **Only notify on failure** — success paths remain silent to avoid notification spam
- Messages are **rich and contextual** (e.g., "Force update failed for router X: connection timeout")

## Capabilities

### New Capabilities
<!-- No new capabilities. This extends existing notification behavior. -->

### Modified Capabilities
<!-- No modified capabilities. This is a backend behavioral fix. -->

## Impact

- **Backend**: `routes_exclusions.py`, `routes_routers.py`, `routes_asns.py`, `routes_settings.py`, `scheduler/manager.py`
- **UX**: All task failures now appear in the Notification Panel (`/notifications`) regardless of whether the user was online when the task ran
- **Data**: More `notifications` table rows on failure (expected and desired)
