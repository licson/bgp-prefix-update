## 1. Backend — Config & Bootstrap

- [x] 1.1 Add `timezone: str = "UTC"` to the Pydantic `Settings` class in `src/irr_daemon/config/__init__.py`
- [x] 1.2 Add `timezone: str` to the `BootstrapResponse` model in `src/irr_daemon/web/routes_auth.py` and populate it via DB

## 2. Backend — Scheduler Timezone

- [x] 2.1 Pass configured timezone to `AsyncIOScheduler(timezone=...)` in `src/irr_daemon/scheduler/manager.py`
- [x] 2.2 Pass configured timezone to `CronTrigger.from_crontab(cron, timezone=...)` in `add_cron_job`

## 3. Frontend — Config Store & Bootstrap

- [x] 3.1 Add `timezone` and `setTimezone` to the Zustand config store in `web/src/store/config.ts`
- [x] 3.2 Read `bootstrap.timezone` and hydrate the store in `web/src/App.tsx`

## 4. Frontend — Date Formatting Utility

- [x] 4.1 Create `web/src/lib/formatDate.ts` with a `formatDate()` function using `toLocaleString(undefined, { timeZone })` that reads from the config store

## 5. Frontend — Replace Inline Date Formatting

- [x] 5.1 Replace date formatting in `pages/RouterDetail.tsx`
- [x] 5.2 Replace date formatting in `pages/RouterManagement.tsx`
- [x] 5.3 Replace date formatting in `pages/router-management/RoutersTab.tsx`
- [x] 5.4 Replace date formatting in `pages/ASNDetail.tsx`
- [x] 5.5 Replace date formatting in `pages/AuditLog.tsx`
- [x] 5.6 Replace date formatting in `pages/Users.tsx`
- [x] 5.7 Replace date formatting in `pages/Exclusions.tsx`
- [x] 5.8 Replace date formatting in `pages/Schedule.tsx`
- [x] 5.9 Replace raw date rendering in `components/NotificationPanel.tsx`

## 6. Verify & Rebuild

- [x] 6.1 Run `npx tsc --noEmit` to confirm no type errors
- [x] 6.2 Build Docker stack and verify daemon starts successfully