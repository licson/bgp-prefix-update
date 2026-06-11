import logging
from typing import Optional
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from irr_daemon.sync_runner import SyncRunner
from irr_daemon.merge.merger import PrefixMerger
from irr_daemon.rpki.client import RoutinatorClient
from irr_daemon.config import settings
from irr_daemon.vault.manager import VaultManager
from irr_daemon.web.notifications import NotificationService
from irr_daemon.web.routes_settings import resolve_setting

log = logging.getLogger(__name__)


class SchedulerManager:
    def __init__(self, pool=None):
        self.scheduler = AsyncIOScheduler()
        self.pool = pool
        self._jobs = {}

    def start(self):
        self.scheduler.start()
        log.info("Scheduler started")

    def shutdown(self):
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            log.info("Scheduler shutdown")

    async def _run_job(self, task_type: str, runner_fn):
        if not self.pool:
            return
        from irr_daemon.web.tasks import get_task_manager
        task_manager = get_task_manager(self.pool)
        if await task_manager.is_running(task_type):
            log.info("Scheduled %s job skipped: already running", task_type)
            return
        task_id = await task_manager.create_task(task_type, triggered_by="scheduler")
        await task_manager.start_task(task_id)
        try:
            async def progress_cb(current: int, total: int, message: str, step: Optional[str] = None):
                progress = int((current / total) * 100) if total > 0 else 0
                await task_manager.update_progress(task_id, progress, message, step=step)
            result = await runner_fn(progress_cb=progress_cb)
            await task_manager.complete_task(task_id, result)
        except Exception as e:
            log.error("Scheduled %s job failed: %s", task_type, e)
            await task_manager.fail_task(task_id, str(e))
            ns = NotificationService(self.pool)
            await ns.create("error", f"Scheduled {task_type} cycle failed: {e}")

    async def _fetch_job(self):
        log.info("Scheduled fetch cycle triggered")
        if not self.pool:
            return
        vault_key = settings.effective_vault_key
        vault_manager = VaultManager(vault_key) if vault_key else None
        routinator_url = await resolve_setting(self.pool, "routinator_url")
        runner = SyncRunner(self.pool, routinator_url, vault_manager)
        await self._run_job("fetch", runner.run_fetch_cycle)

    async def _push_job(self):
        log.info("Scheduled push cycle triggered")
        if not self.pool:
            return
        vault_key = settings.effective_vault_key
        vault_manager = VaultManager(vault_key) if vault_key else None
        routinator_url = await resolve_setting(self.pool, "routinator_url")
        runner = SyncRunner(self.pool, routinator_url, vault_manager)
        await self._run_job("push", runner.run_push_cycle)

    async def _bogon_sync_job(self):
        log.info("Scheduled bogon sync triggered")
        if not self.pool:
            return
        from irr_daemon.web.routes_exclusions import _run_bogon_sync_bg
        from irr_daemon.web.tasks import get_task_manager
        task_manager = get_task_manager(self.pool)
        if await task_manager.is_running("bogon_sync"):
            log.info("Scheduled bogon sync skipped: already running")
            return
        task_id = await task_manager.create_task("bogon_sync", triggered_by="scheduler")
        try:
            await _run_bogon_sync_bg(self.pool, task_id, "scheduler")
        except Exception as e:
            log.warning("Bogon sync failed: %s", e)
            ns = NotificationService(self.pool)
            await ns.create("warning", f"Bogon sync failed: {e}")

    async def _audit_log_cleanup_job(self):
        log.info("Scheduled audit log cleanup triggered")
        if not self.pool:
            return
        from irr_daemon.web.routes_settings import _run_audit_log_cleanup_bg
        from irr_daemon.web.tasks import get_task_manager
        task_manager = get_task_manager(self.pool)
        if await task_manager.is_running("audit_log_cleanup"):
            log.info("Scheduled audit log cleanup skipped: already running")
            return
        task_id = await task_manager.create_task("audit_log_cleanup", triggered_by="scheduler")
        try:
            await _run_audit_log_cleanup_bg(self.pool, task_id, "scheduler")
        except Exception as e:
            log.warning("Audit log cleanup failed: %s", e)

    def add_cron_job(self, job_id: str, func, cron_expression: str):
        trigger = CronTrigger.from_crontab(cron_expression)
        self.scheduler.add_job(func, trigger, id=job_id, replace_existing=True)
        self._jobs[job_id] = cron_expression
        log.info("Scheduled job '%s' with cron: %s", job_id, cron_expression)

    def remove_job(self, job_id: str):
        if job_id in self._jobs:
            self.scheduler.remove_job(job_id)
            del self._jobs[job_id]

    def get_jobs(self):
        return list(self._jobs.items())

    async def load_from_db(self):
        if not self.pool:
            return
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM schedule_config WHERE enabled = true")
            for row in rows:
                job_type = row["job_type"]
                cron = row["cron_expression"]
                try:
                    if job_type == "fetch":
                        self.add_cron_job("fetch", self._fetch_job, cron)
                    elif job_type == "push":
                        self.add_cron_job("push", self._push_job, cron)
                    elif job_type == "bogon_sync":
                        self.add_cron_job("bogon_sync", self._bogon_sync_job, cron)
                except Exception as e:
                    log.warning("Failed to load scheduled job %s: %s", job_type, e)
        # Always register audit log cleanup as a daily job
        try:
            self.add_cron_job("audit_log_cleanup", self._audit_log_cleanup_job, "0 3 * * *")
        except Exception as e:
            log.warning("Failed to register audit log cleanup job: %s", e)
