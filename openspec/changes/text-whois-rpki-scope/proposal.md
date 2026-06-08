## Why

The IRR fetcher currently returns zero prefixes from 5 of 8 reachable IRR databases (RIPE, APNIC, AfriNIC, LACNIC) because they use text-based RPSL whois protocol, not the IRRd binary protocol. Additionally, RPKI-only prefix inclusion is scoped to origin ASNs found in IRR data, which drops prefixes for AS-SET member ASNs that have RPKI ROAs but zero IRR route objects (e.g., AS136739 has 0 IRR routes but a valid RPKI ROA). This causes significant coverage gaps in prefix discovery.

## What Changes

- **New: RPSL text whois client** — Implement `RPSLWhoisClient` for RIPE, APNIC, AfriNIC, LACNIC using the text-based whois protocol (`-i origin AS{n}` for routes, `{as-set-name}` for AS-SET members)
- **Remove: LEVEL3** — Remove `rr.level3.net` from IRR database list (permanently unreachable, 15s timeout every cycle)
- **Fix: RPKI-only ASN scoping** — Change RPKI-only prefix filter from `irr_asns` (ASNs present in IRR data) to the union of `irr_asns` and all AS-SET member ASNs (recursively expanded), so downstream ASNs with only RPKI ROAs are included
- **Add: AS-SET member ASN tracking** — `FetchResult` gains an `as_set_member_asns` field populated from AS-SET expansion across all databases

## Capabilities

### New Capabilities
- `rpsl-whois-client`: Text-based RPSL whois protocol client for querying route/route6/as-set objects from RIPE, APNIC, AfriNIC, LACNIC
- `as-set-member-scope`: AS-SET member ASN discovery and propagation for RPKI-only prefix inclusion

### Modified Capabilities
- *(none — no existing specs are changing at the requirement level)*

## Impact

- **New file**: `src/irr_daemon/irr/rpsl_client.py`
- **Modified**: `src/irr_daemon/irr/fetcher.py` — dispatch by protocol, LEVEL3 removal, as_set_member_asns tracking
- **Modified**: `src/irr_daemon/merge/merger.py` — accept `as_set_member_asns`, expand RPKI scoping
- **Modified**: `src/irr_daemon/sync_runner.py` — pass as_set_member_asns from fetcher to merger
- **Tests**: new `tests/test_rpsl_client.py`, updated `tests/test_merge.py` and `tests/test_irr_fetcher.py`
- **Dependencies**: none new (uses stdlib `asyncio.open_connection` like IRRdClient)