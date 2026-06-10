from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional

from irr_daemon.web.auth import get_current_user, require_role
from irr_daemon.web.pagination import paginated_response


def register_asn_routes(app, pool, audit_logger):
    router = APIRouter(prefix="/api/asns", tags=["asns"])

    class ASNCreate(BaseModel):
        asn: int
        as_set: str
        irr_sources: Optional[str] = None
        max_prefix_length_v4: int = 24
        max_prefix_length_v6: int = 48
        naming_format_v4: str = "AS%d-PO"
        naming_format_v6: str = "AS%d-PO-v6"

    class ASNUpdate(BaseModel):
        as_set: Optional[str] = None
        irr_sources: Optional[str] = None
        max_prefix_length_v4: Optional[int] = None
        max_prefix_length_v6: Optional[int] = None
        naming_format_v4: Optional[str] = None
        naming_format_v6: Optional[str] = None
        enabled: Optional[bool] = None

    @router.get("")
    async def list_asns(
        limit: int = 25,
        offset: int = 0,
        search: Optional[str] = None,
        current_user: dict = Depends(get_current_user),
    ):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            if search:
                pattern = f"%{search}%"
                total_row = await conn.fetchrow(
                    "SELECT COUNT(*) as cnt FROM asns WHERE asn::text ILIKE $1 OR as_set ILIKE $1",
                    pattern,
                )
                rows = await conn.fetch(
                    "SELECT * FROM asns WHERE asn::text ILIKE $1 OR as_set ILIKE $1 ORDER BY asn LIMIT $2 OFFSET $3",
                    pattern, limit, offset,
                )
            else:
                total_row = await conn.fetchrow("SELECT COUNT(*) as cnt FROM asns")
                rows = await conn.fetch(
                    "SELECT * FROM asns ORDER BY asn LIMIT $1 OFFSET $2",
                    limit, offset,
                )
            return paginated_response(
                items=[dict(r) for r in rows],
                total=total_row["cnt"] if total_row else 0,
                limit=limit,
                offset=offset,
            )

    @router.post("")
    async def create_asn(req: ASNCreate, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM asns WHERE asn = $1", req.asn)
            if existing:
                raise HTTPException(status_code=409, detail="ASN already tracked")
            row = await conn.fetchrow(
                "INSERT INTO asns (asn, as_set, irr_sources, max_prefix_length_v4, max_prefix_length_v6, "
                "naming_format_v4, naming_format_v6, enabled, created_at, updated_at) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7, true, $8, $9) RETURNING id",
                req.asn, req.as_set, req.irr_sources, req.max_prefix_length_v4,
                req.max_prefix_length_v6, req.naming_format_v4, req.naming_format_v6,
                datetime.utcnow(), datetime.utcnow(),
            )
            await audit_logger.log(current_user["sub"], current_user["username"], "create_asn", "asn", str(req.asn), role=current_user.get("role"))
            return {"id": row["id"], "asn": req.asn}

    @router.put("/{asn_id}")
    async def update_asn(asn_id: int, req: ASNUpdate, current_user: dict = Depends(require_role("operator"))):
        fields = []
        values = []
        idx = 1
        for field, value in req.model_dump(exclude_none=True).items():
            fields.append(f"{field} = ${idx}")
            values.append(value)
            idx += 1
        if not fields:
            raise HTTPException(status_code=400, detail="No fields to update")
        fields.append(f"updated_at = ${idx}")
        values.append(datetime.utcnow())
        values.append(asn_id)
        query = f"UPDATE asns SET {', '.join(fields)} WHERE id = ${idx + 1}"
        async with pool.acquire() as conn:
            await conn.execute(query, *values)
            await audit_logger.log(current_user["sub"], current_user["username"], "update_asn", "asn", str(asn_id), role=current_user.get("role"))
            return {"updated": True}

    @router.delete("/{asn_id}")
    async def delete_asn(asn_id: int, current_user: dict = Depends(require_role("operator"))):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("DELETE FROM asns WHERE id = $1 RETURNING asn", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
            await audit_logger.log(current_user["sub"], current_user["username"], "delete_asn", "asn", str(row["asn"]), role=current_user.get("role"))
            return {"deleted": row["asn"]}

    @router.get("/{asn_id}")
    async def get_asn(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM asns WHERE id = $1", asn_id)
            if not row:
                raise HTTPException(status_code=404, detail="ASN not found")
            return dict(row)

    @router.get("/{asn_id}/status")
    async def get_asn_status(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            last_run = await conn.fetchrow(
                "SELECT id, completed_at FROM sync_runs WHERE sync_type = 'fetch' AND status IN ('success', 'partial') ORDER BY started_at DESC LIMIT 1"
            )

            rpki_counts = await conn.fetch(
                "SELECT rpki_status, COUNT(*) as cnt FROM prefixes WHERE asn_id = $1 GROUP BY rpki_status",
                asn_id,
            )

            invalid_count = 0
            if last_run:
                invalid_row = await conn.fetchrow(
                    "SELECT COUNT(*) as cnt FROM prefix_history WHERE asn_id = $1 AND action = 'dropped' AND rpki_status = 'Invalid' AND sync_run_id = $2",
                    asn_id, last_run["id"],
                )
                invalid_count = invalid_row["cnt"] if invalid_row else 0

            prefix_rows = await conn.fetch(
                "SELECT irr_sources FROM prefixes WHERE asn_id = $1",
                asn_id,
            )

            irr_source_counts = {
                "RADB": 0, "APNIC": 0, "RIPE": 0, "ARIN": 0,
                "LACNIC": 0, "AfriNIC": 0, "LEVEL3": 0, "NTTCOM": 0, "ALTDB": 0,
            }
            for row in prefix_rows:
                if row["irr_sources"]:
                    for source in row["irr_sources"].split(","):
                        source = source.strip()
                        if source in irr_source_counts:
                            irr_source_counts[source] += 1

            total_prefixes = len(prefix_rows)
            rpki = {"valid": 0, "invalid": invalid_count, "not_found": 0, "rpki_only": 0}
            for row in rpki_counts:
                status = row["rpki_status"]
                cnt = row["cnt"]
                if status == "Valid":
                    rpki["valid"] = cnt
                elif status == "NotFound":
                    rpki["not_found"] = cnt

            rpki_only_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefixes WHERE asn_id = $1 AND is_rpki_only = true",
                asn_id,
            )
            rpki["rpki_only"] = rpki_only_row["cnt"] if rpki_only_row else 0

            return {
                "last_updated": last_run["completed_at"].isoformat() if last_run and last_run["completed_at"] else None,
                "total_prefixes": total_prefixes,
                "rpki": rpki,
                "irr_sources": irr_source_counts,
            }

    @router.get("/{asn_id}/prefixes")
    async def get_prefixes(asn_id: int, limit: int = 50, offset: int = 0, current_user: dict = Depends(get_current_user)):
        if limit < 1:
            limit = 1
        if limit > 500:
            limit = 500
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefixes WHERE asn_id = $1", asn_id
            )
            rows = await conn.fetch(
                "SELECT * FROM prefixes WHERE asn_id = $1 ORDER BY prefix LIMIT $2 OFFSET $3",
                asn_id, limit, offset,
            )
            return {
                "items": [dict(r) for r in rows],
                "total": total_row["cnt"] if total_row else 0,
                "limit": limit,
                "offset": offset,
            }

    @router.get("/{asn_id}/diff")
    async def get_diff(asn_id: int, current_user: dict = Depends(get_current_user)):
        async with pool.acquire() as conn:
            last_run = await conn.fetchrow(
                "SELECT id FROM sync_runs WHERE sync_type = 'fetch' ORDER BY started_at DESC LIMIT 1"
            )
            if not last_run:
                return {"added": [], "removed": [], "unchanged": []}
            rows = await conn.fetch(
                "SELECT * FROM prefix_history WHERE asn_id = $1 AND sync_run_id = $2 ORDER BY changed_at DESC",
                asn_id, last_run["id"],
            )
            added = [dict(r) for r in rows if r["action"] == "added"]
            removed = [dict(r) for r in rows if r["action"] == "removed"]
            return {"added": added, "removed": removed}

    @router.get("/{asn_id}/history")
    async def get_history(asn_id: int, limit: int = 100, offset: int = 0, current_user: dict = Depends(get_current_user)):
        if limit < 1:
            limit = 1
        if limit > 1000:
            limit = 1000
        if offset < 0:
            offset = 0
        async with pool.acquire() as conn:
            total_row = await conn.fetchrow(
                "SELECT COUNT(*) as cnt FROM prefix_history WHERE asn_id = $1", asn_id
            )
            rows = await conn.fetch(
                "SELECT * FROM prefix_history WHERE asn_id = $1 ORDER BY changed_at DESC LIMIT $2 OFFSET $3",
                asn_id, limit, offset,
            )
            return {
                "items": [dict(r) for r in rows],
                "total": total_row["cnt"] if total_row else 0,
                "limit": limit,
                "offset": offset,
            }

    app.include_router(router)