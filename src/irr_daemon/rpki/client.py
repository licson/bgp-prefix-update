import logging
from typing import List, Tuple, Optional
from dataclasses import dataclass

import httpx

log = logging.getLogger(__name__)


class RoutinatorUnavailable(Exception):
    pass


@dataclass
class RPKIValidation:
    prefix: str
    origin_asn: int
    status: str  # Valid, Invalid, NotFound


@dataclass
class RPKIPrefix:
    prefix: str
    max_length: int
    origin_asn: int


class RoutinatorClient:
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def _get(self, path: str) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.get(f"{self.base_url}{path}")
            r.raise_for_status()
            return r.json()

    async def validate_prefix(self, prefix: str, origin_asn: int) -> RPKIValidation:
        try:
            data = await self._get(
                f"/validity?asn={origin_asn}&prefix={prefix}"
            )
            validity = data.get("validated_route", {}).get("validity", {})
            if isinstance(validity, dict):
                raw_state = validity.get("state", "not_found")
                if raw_state == "valid":
                    status = "Valid"
                elif raw_state == "invalid":
                    status = "Invalid"
                else:
                    status = "NotFound"
            else:
                status = str(validity) if validity else "NotFound"
            return RPKIValidation(prefix=prefix, origin_asn=origin_asn, status=status)
        except httpx.HTTPError as e:
            log.warning("Routinator prefix validation failed: %s", e)
            raise RoutinatorUnavailable(str(e))
        except Exception as e:
            log.warning("Routinator prefix validation unexpected error: %s", e)
            raise RoutinatorUnavailable(str(e))

    async def validate_prefixes_batch(
        self, prefixes: List[Tuple[str, int]]
    ) -> List[RPKIValidation]:
        results = []
        import asyncio
        tasks = [self.validate_prefix(p, asn) for p, asn in prefixes]
        done = await asyncio.gather(*tasks, return_exceptions=True)
        for item in done:
            if isinstance(item, RPKIValidation):
                results.append(item)
            elif isinstance(item, RoutinatorUnavailable):
                raise item
            elif isinstance(item, Exception):
                raise RoutinatorUnavailable(str(item))
        return results

    async def get_vrps(self) -> List[RPKIPrefix]:
        try:
            data = await self._get("/json")
            roas = []
            for entry in data.get("roas", []):
                prefix = entry.get("prefix", "")
                max_length = entry.get("maxLength", 0)
                asn_str = entry.get("asn", "")
                try:
                    asn = int(asn_str.replace("AS", ""))
                except ValueError:
                    log.warning("Malformed ASN in VRP data: %s", asn_str)
                    continue
                roas.append(RPKIPrefix(prefix=prefix, max_length=max_length, origin_asn=asn))
            return roas
        except httpx.HTTPError as e:
            log.warning("Routinator VRP export failed: %s", e)
            raise RoutinatorUnavailable(str(e))
        except Exception as e:
            log.warning("Routinator VRP export unexpected error: %s", e)
            raise RoutinatorUnavailable(str(e))

    async def check_health(self) -> bool:
        try:
            await self._get("/api/v1/status")
            return True
        except Exception:
            return False
