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

    async def _fetch_job(self):
        log.info("Scheduled fetch cycle triggered")
        if not self.pool:
            return
        vault_key = settings.effective_vault_key
        vault_manager = VaultManager(vault_key) if vault_key else None
        runner = SyncRunner(self.pool, settings.routinator_url, vault_manager)
        try:
            await runner.run_fetch_cycle()
        except Exception as e:
            log.error("Scheduled fetch cycle failed: %s", e)
            ns = NotificationService(self.pool)
            await ns.create("error", f"Scheduled fetch cycle failed: {e}")

    async def _push_job(self):
        log.info("Scheduled push cycle triggered")
        if not self.pool:
            return
        vault_key = settings.effective_vault_key
        vault_manager = VaultManager(vault_key) if vault_key else None
        runner = SyncRunner(self.pool, settings.routinator_url, vault_manager)
        try:
            await runner.run_push_cycle()
        except Exception as e:
            log.error("Scheduled push cycle failed: %s", e)
            ns = NotificationService(self.pool)
            await ns.create("error", f"Scheduled push cycle failed: {e}")

    async def _bogon_sync_job(self):
        log.info("Scheduled bogon sync triggered")
        if not self.pool:
            return
        merger = PrefixMerger(routinator_client=RoutinatorClient(settings.routinator_url))
        try:
            prefixes = await merger.sync_bogon_lists()
            async with self.pool.acquire() as conn:
                await conn.execute("DELETE FROM bogon_prefixes")
                for prefix in prefixes:
                    ip_version = 6 if ":" in prefix else 4
                    await conn.execute(
                        "INSERT INTO bogon_prefixes (prefix, ip_version, synced_at) VALUES ($1, $2, $3)",
                        prefix, ip_version, datetime.utcnow(),
                    )
            log.info("Bogon sync complete: %d prefixes", len(prefixes))
        except Exception as e:
            log.warning("Bogon sync failed: %s", e)
            ns = NotificationService(self.pool)
            await ns.create("warning", f"Bogon sync failed: {e}")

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
