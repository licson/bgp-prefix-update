import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from irr_daemon.irr.fetcher import IRRFetcher, FetchResult
from irr_daemon.rpki.client import RoutinatorClient
from irr_daemon.merge.merger import PrefixMerger, MergedPrefix
from irr_daemon.merge.aggregate import aggregate_prefixes, AggregatedPrefix
from irr_daemon.config.generator import ConfigGenerator, AsnConfig
from irr_daemon.router.deployer import RouterDeployer, RouterConnection, PushResult
from irr_daemon.web.notifications import NotificationService
from irr_daemon.vault.manager import VaultManager, VaultError

log = logging.getLogger(__name__)


class SyncRunner:
    def __init__(self, pool, routinator_url: str, vault_manager: Optional[VaultManager] = None):
        self.pool = pool
        self.routinator_client = RoutinatorClient(routinator_url)
        self.irr_fetcher = IRRFetcher()
        self.config_generator = ConfigGenerator()
        self.deployer = RouterDeployer()
        self.vault_manager = vault_manager

    async def run_fetch_cycle(self, progress_cb=None) -> dict:
        log.info("Starting fetch cycle")
        async with self.pool.acquire() as conn:
            asns = await conn.fetch("SELECT * FROM asns WHERE enabled = true")
            bogon_rows = await conn.fetch("SELECT prefix FROM bogon_prefixes")
            bogons = {r["prefix"] for r in bogon_rows}
            exclusion_rows = await conn.fetch("SELECT prefix FROM custom_exclusions")
            exclusions = {r["prefix"] for r in exclusion_rows}
            asn_exclusion_rows = await conn.fetch("SELECT asn FROM asn_exclusions")
            asn_exclusions = {r["asn"] for r in asn_exclusion_rows}

        # Insert sync_run row
        async with self.pool.acquire() as conn:
            sync_run = await conn.fetchrow(
                "INSERT INTO sync_runs (sync_type, status, triggered_by, started_at) "
                "VALUES ('fetch', 'running', 'manual', $1) RETURNING id",
                datetime.utcnow(),
            )
        sync_run_id = sync_run["id"]

        results = {
            "asns_queried": 0,
            "total_prefixes": 0,
            "errors": [],
            "unreachable_dbs": [],
            "rpki_outage": False,
        }

        total_added = 0
        total_removed = 0
        total_before = 0
        total_after = 0
        total_asns = len(asns)

        for idx, asn_row in enumerate(asns, start=1):
            asn_number = asn_row.get("asn", "?")
            if progress_cb:
                await progress_cb(idx, total_asns, f"Fetching ASN {asn_number} ({idx}/{total_asns})", step="fetching")
            try:
                asn = asn_row["asn"]
                as_set = asn_row["as_set"]
                db_overrides = {}
                if asn_row.get("irr_sources"):
                    db_overrides[str(asn)] = asn_row["irr_sources"].split(",")

                self.irr_fetcher.db_overrides = db_overrides
                fetch_result = await self.irr_fetcher.fetch_asn(asn, as_set)
                results["asns_queried"] += 1
                results["errors"].extend(fetch_result.errors)
                results["unreachable_dbs"].extend(fetch_result.unreachable_dbs)

                merger = PrefixMerger(
                    routinator_client=self.routinator_client,
                    bogon_prefixes=bogons,
                    exclusions=exclusions,
                    asn_exclusions=asn_exclusions,
                    max_prefix_length_v4=asn_row.get("max_prefix_length_v4", 24),
                    max_prefix_length_v6=asn_row.get("max_prefix_length_v6", 48),
                )

                merged = await merger.merge(fetch_result.prefixes, as_set_member_asns=fetch_result.as_set_member_asns)
                valid = merger.get_valid(merged)
                dropped = merger.get_dropped(merged)

                aggregated = await aggregate_prefixes(valid)
                results["total_prefixes"] += len(aggregated)

                async with self.pool.acquire() as conn:
                    old_prefixes = await conn.fetch(
                        "SELECT prefix, origin_asn, ip_version, irr_sources, rpki_status "
                        "FROM prefixes WHERE asn_id = $1", asn_row["id"]
                    )
                    old_set = {r["prefix"] for r in old_prefixes}
                    new_set = {a.prefix for a in aggregated}

                    added = new_set - old_set
                    removed = old_set - new_set
                    total_added += len(added)
                    total_removed += len(removed)
                    total_before += len(old_set)
                    total_after += len(new_set)

                    # Record prefix history for added
                    for a in aggregated:
                        if a.prefix in added:
                            await conn.execute(
                                "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, sync_run_id, changed_at) "
                                "VALUES ($1, $2, $3, $4, 'added', $5, $6, $7)",
                                asn_row["id"], a.prefix, a.origin_asn, a.ip_version,
                                ",".join(sorted(a.irr_sources)), sync_run_id, datetime.utcnow(),
                            )

                    # Record prefix history for removed
                    for old in old_prefixes:
                        if old["prefix"] in removed:
                            await conn.execute(
                                "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, sync_run_id, changed_at) "
                                "VALUES ($1, $2, $3, $4, 'removed', $5, $6, $7)",
                                asn_row["id"], old["prefix"], old["origin_asn"], old["ip_version"],
                                old["irr_sources"] or "", sync_run_id, datetime.utcnow(),
                            )
                            await conn.execute(
                                "DELETE FROM prefixes WHERE asn_id = $1 AND prefix = $2",
                                asn_row["id"], old["prefix"],
                            )

                    # Record prefix history for dropped prefixes
                    for dp in dropped:
                        await conn.execute(
                            "INSERT INTO prefix_history (asn_id, prefix, origin_asn, ip_version, action, irr_sources, rpki_status, sync_run_id, changed_at) "
                            "VALUES ($1, $2, $3, $4, 'dropped', $5, $6, $7, $8)",
                            asn_row["id"], dp.prefix, dp.origin_asn, dp.ip_version,
                            ",".join(sorted(dp.irr_sources)), dp.rpki_status, sync_run_id, datetime.utcnow(),
                        )

                    # Upsert current prefixes with RPKI metadata
                    for a in aggregated:
                        # Find matching merged prefix for RPKI metadata
                        rpki_status = None
                        is_rpki_only = False
                        for mp in valid:
                            if mp.prefix == a.prefix and mp.origin_asn == a.origin_asn:
                                rpki_status = mp.rpki_status
                                is_rpki_only = mp.is_rpki_only
                                break

                        await conn.execute(
                            "INSERT INTO prefixes (asn_id, prefix, origin_asn, ip_version, irr_sources, rpki_status, is_rpki_only, first_seen, last_seen) "
                            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $8) "
                            "ON CONFLICT ON CONSTRAINT unique_prefix DO UPDATE SET "
                            "last_seen = $8, irr_sources = $5, rpki_status = $6, is_rpki_only = $7",
                            asn_row["id"], a.prefix, a.origin_asn, a.ip_version,
                            ",".join(sorted(a.irr_sources)),
                            rpki_status, is_rpki_only, datetime.utcnow(),
                        )

            except Exception as e:
                log.error("Error processing ASN %d: %s", asn_row["asn"], e)
                results["errors"].append(f"ASN {asn_row['asn']}: {e}")

        # Update sync_run on completion
        status = "success" if not results["errors"] else "partial"
        errors_text = "\n".join(results["errors"]) if results["errors"] else None
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE sync_runs SET status = $1, completed_at = $2, asns_queried = $3, "
                "prefixes_before = $4, prefixes_after = $5, prefixes_added = $6, prefixes_removed = $7, errors = $8 "
                "WHERE id = $9",
                status, datetime.utcnow(), results["asns_queried"],
                total_before, total_after, total_added, total_removed,
                errors_text, sync_run_id,
            )

        # Create notification if changes detected
        if total_added or total_removed:
            ns = NotificationService(self.pool)
            await ns.create(
                "info",
                f"Fetch cycle complete: {total_added} prefixes added, {total_removed} prefixes removed",
            )

        log.info("Fetch cycle complete: %d ASNs queried, %d prefixes", results["asns_queried"], results["total_prefixes"])
        return results

    async def run_push_cycle(self, progress_cb=None) -> dict:
        log.info("Starting push cycle")
        results = {"routers_pushed": 0, "succeeded": 0, "failed": 0, "errors": []}

        async with self.pool.acquire() as conn:
            routers = await conn.fetch("SELECT * FROM routers WHERE enabled = true")
            asns = await conn.fetch("SELECT * FROM asns WHERE enabled = true")

        # Insert sync_run row
        async with self.pool.acquire() as conn:
            sync_run = await conn.fetchrow(
                "INSERT INTO sync_runs (sync_type, status, triggered_by, started_at) "
                "VALUES ('push', 'running', 'manual', $1) RETURNING id",
                datetime.utcnow(),
            )
        sync_run_id = sync_run["id"]

        router_configs = []
        total_routers = len(routers)
        composite_total = total_routers * 2
        for idx, router in enumerate(routers, start=1):
            router_name = router.get("name", f"router-{router['id']}")
            if progress_cb:
                await progress_cb(idx, composite_total, f"Connecting to {router_name} ({idx}/{total_routers})", step="connecting")
            try:
                prefixes_by_asn: dict = {}
                asn_configs = []
                if asns:
                    asn_ids = [a["id"] for a in asns]
                    async with self.pool.acquire() as conn:
                        batch_prefixes = await conn.fetch(
                            "SELECT * FROM prefixes WHERE asn_id = ANY($1::int[])", asn_ids
                        )
                    for pr in batch_prefixes:
                        asn_id = pr["asn_id"]
                        asn_row = next((a for a in asns if a["id"] == asn_id), None)
                        irr_sources = set((pr["irr_sources"] or "").split(",")) if asn_row else set()
                        real_asn = asn_row["asn"] if asn_row else 0
                        if real_asn not in prefixes_by_asn:
                            prefixes_by_asn[real_asn] = []
                        prefixes_by_asn[real_asn].append(AggregatedPrefix(
                            prefix=pr["prefix"],
                            origin_asn=pr["origin_asn"],
                            ip_version=pr["ip_version"],
                            irr_sources=irr_sources,
                        ))
                    for a in asns:
                        asn_configs.append(AsnConfig(
                            asn=a["asn"],
                            naming_format_v4=a.get("naming_format_v4", "AS%d-PO"),
                            naming_format_v6=a.get("naming_format_v6", "AS%d-PO-v6"),
                            max_prefix_length_v4=a.get("max_prefix_length_v4", 24),
                            max_prefix_length_v6=a.get("max_prefix_length_v6", 48),
                        ))

                if progress_cb:
                    await progress_cb(idx, composite_total, f"Generating config for {router_name} ({idx}/{total_routers})", step="generating")

                platform = router["platform"]
                config_text = self.config_generator.generate(
                    platform, asn_configs, prefixes_by_asn
                )

                # Retrieve vault credentials
                conn_info = None
                if self.vault_manager:
                    async with self.pool.acquire() as conn:
                        vault_row = await conn.fetchrow(
                            "SELECT * FROM vault_entries WHERE router_id = $1", router["id"]
                        )
                    if vault_row:
                        try:
                            encrypted = {
                                "password": vault_row.get("encrypted_password"),
                                "private_key": vault_row.get("encrypted_private_key"),
                            }
                            decrypted = self.vault_manager.retrieve(encrypted)
                            conn_info = RouterConnection(
                                hostname=router["hostname"],
                                port=router["port"],
                                username=vault_row.get("username", ""),
                                password=decrypted.get("password"),
                                private_key=decrypted.get("private_key"),
                            )
                            VaultManager.discard(decrypted)
                        except VaultError as e:
                            log.error("Vault error for router %s: %s", router["name"], e)
                            results["errors"].append(f"Router {router['name']}: {e}")
                            continue

                if conn_info:
                    router_configs.append({
                        "router_id": router["id"],
                        "config_text": config_text,
                        "platform": platform,
                        "conn_info": conn_info,
                        "dry_run": router["dry_run"],
                    })
                else:
                    log.warning("No vault credentials for router %s; skipping", router["name"])
                    results["errors"].append(f"Router {router['name']}: no credentials")

            except Exception as e:
                log.error("Error preparing router %s: %s", router.get("name", "unknown"), e)
                results["errors"].append(f"Router {router.get('name', 'unknown')}: {e}")

        # Push to routers concurrently with per-completion progress
        if progress_cb and router_configs:
            await progress_cb(total_routers, composite_total, f"Pushing to {len(router_configs)} routers...", step="pushing")

        push_tasks = [
            asyncio.create_task(self.deployer.push_config(
                router_id=rc["router_id"],
                config_text=rc["config_text"],
                platform=rc["platform"],
                conn_info=rc["conn_info"],
                dry_run=rc.get("dry_run", False),
            ))
            for rc in router_configs
        ]

        pushed = 0
        push_results = []
        for coro in asyncio.as_completed(push_tasks):
            try:
                result = await coro
            except Exception as e:
                result = PushResult(router_id=0, success=False, dry_run=False, error=str(e))
            pushed += 1
            if isinstance(result, PushResult):
                push_results.append(result)
            else:
                push_results.append(PushResult(router_id=0, success=False, dry_run=False, error=str(result)))
            if progress_cb:
                await progress_cb(total_routers + pushed, composite_total,
                                  f"Pushed {pushed}/{len(router_configs)} routers", step="pushing")

        if progress_cb and push_results:
            await progress_cb(composite_total, composite_total,
                              f"Push complete: {sum(1 for p in push_results if p.success)} succeeded, "
                              f"{sum(1 for p in push_results if not p.success)} failed")

        for pr in push_results:
            results["routers_pushed"] += 1
            if pr.success:
                results["succeeded"] += 1
            else:
                results["failed"] += 1

            # Update router last push status
            async with self.pool.acquire() as conn:
                await conn.execute(
                    "UPDATE routers SET last_push_at = $1, last_push_result = $2, last_push_error = $3 WHERE id = $4",
                    datetime.utcnow(),
                    "success" if pr.success else "failure",
                    pr.error,
                    pr.router_id,
                )

        # Update sync_run
        status = "success" if results["failed"] == 0 else "partial"
        errors_text = "\n".join(results["errors"]) if results["errors"] else None
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE sync_runs SET status = $1, completed_at = $2, routers_pushed = $3, "
                "routers_succeeded = $4, routers_failed = $5, errors = $6 WHERE id = $7",
                status, datetime.utcnow(), results["routers_pushed"],
                results["succeeded"], results["failed"], errors_text, sync_run_id,
            )

        # Create notification on failure
        if results["failed"]:
            ns = NotificationService(self.pool)
            failed_names = [f"Router {pr.router_id}" for pr in push_results if not pr.success]
            await ns.create(
                "error",
                f"Push cycle failed for {results['failed']} router(s): {', '.join(failed_names)}",
            )

        log.info("Push cycle complete: %d routers", results["routers_pushed"])
        return results

    async def push_single_router(self, router_id: int, force: bool = False, progress_cb=None) -> dict:
        log.info("Pushing to single router %d (force=%s)", router_id, force)
        if progress_cb:
            await progress_cb(0, 1, "Connecting to router...")
        async with self.pool.acquire() as conn:
            router = await conn.fetchrow("SELECT * FROM routers WHERE id = $1", router_id)
            asns = await conn.fetch("SELECT * FROM asns WHERE enabled = true")

        if not router:
            return {"error": "Router not found"}

        prefixes_by_asn: dict = {}
        asn_configs = []
        if asns:
            asn_ids = [a["id"] for a in asns]
            batch_prefixes = await self.pool.fetch(
                "SELECT * FROM prefixes WHERE asn_id = ANY($1::int[])", asn_ids
            )
            for pr in batch_prefixes:
                asn_id = pr["asn_id"]
                asn_row = next((a for a in asns if a["id"] == asn_id), None)
                irr_sources = set((pr["irr_sources"] or "").split(",")) if asn_row else set()
                real_asn = asn_row["asn"] if asn_row else 0
                if real_asn not in prefixes_by_asn:
                    prefixes_by_asn[real_asn] = []
                prefixes_by_asn[real_asn].append(AggregatedPrefix(
                    prefix=pr["prefix"],
                    origin_asn=pr["origin_asn"],
                    ip_version=pr["ip_version"],
                    irr_sources=irr_sources,
                ))
            for a in asns:
                asn_configs.append(AsnConfig(
                    asn=a["asn"],
                    naming_format_v4=a.get("naming_format_v4", "AS%d-PO"),
                    naming_format_v6=a.get("naming_format_v6", "AS%d-PO-v6"),
                    max_prefix_length_v4=a.get("max_prefix_length_v4", 24),
                    max_prefix_length_v6=a.get("max_prefix_length_v6", 48),
                ))

        platform = router["platform"]
        config_text = self.config_generator.generate(
            platform, asn_configs, prefixes_by_asn,
        )

        is_dry_run = not force and router["dry_run"]

        if is_dry_run:
            if progress_cb:
                await progress_cb(1, 1, "Dry-run mode — config preview generated")
            return {
                "router_id": router_id,
                "success": True,
                "dry_run": True,
                "diff": config_text,
                "error": None,
            }

        conn_info = None
        if self.vault_manager:
            async with self.pool.acquire() as conn:
                vault_row = await conn.fetchrow(
                    "SELECT * FROM vault_entries WHERE router_id = $1", router["id"]
                )
            if vault_row:
                try:
                    encrypted = {
                        "password": vault_row.get("encrypted_password"),
                        "private_key": vault_row.get("encrypted_private_key"),
                    }
                    decrypted = self.vault_manager.retrieve(encrypted)
                    conn_info = RouterConnection(
                        hostname=router["hostname"],
                        port=router["port"],
                        username=vault_row.get("username", ""),
                        password=decrypted.get("password"),
                        private_key=decrypted.get("private_key"),
                    )
                    VaultManager.discard(decrypted)
                except VaultError as e:
                    log.error("Vault error for router %d: %s", router_id, e)
                    return {"error": str(e)}

        if not conn_info:
            return {"error": "No vault credentials for router"}

        result = await self.deployer.push_config(
            router_id=router["id"],
            config_text=config_text,
            platform=platform,
            conn_info=conn_info,
            dry_run=False,
        )

        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE routers SET last_push_at = $1, last_push_result = $2, last_push_error = $3 WHERE id = $4",
                datetime.utcnow(),
                "success" if result.success else "failure",
                result.error,
                router["id"],
            )

        return {
            "router_id": router_id,
            "success": result.success,
            "dry_run": result.dry_run,
            "diff": result.diff,
            "error": result.error,
        }
