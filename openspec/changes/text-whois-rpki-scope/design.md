## Context

The IRR fetcher (`IRRFetcher`) dispatches queries to 9 IRR databases, all using the same `IRRdClient` class which implements the IRRd binary protocol (`!g`/`!6`/`!i` commands). However, RIPE, APNIC, AfriNIC, and LACNIC use text-based RPSL whois (RFC 2622), not the IRRd binary protocol. They return `%`-prefixed comments and RPSL objects (e.g., `route:` lines), not the compact `A{bytes}\n{data}\nC` format.

Additionally, the `PrefixMerger` scopes RPKI-only prefix inclusion to origin ASNs present in IRR data (`irr_asns`). AS-SET member ASNs with RPKI ROAs but zero IRR route objects (like AS136739) are entirely excluded.

## Goals / Non-Goals

**Goals:**
- Add RPSL text whois support for RIPE, APNIC, AfriNIC, LACNIC to recover ~70+ additional prefixes
- Include RPKI-only prefixes for all AS-SET member ASNs (currently only the primary ASN's prefixes are included)
- Remove permanently-unreachable LEVEL3 to save 15s per fetch cycle
- Achieve parity with existing IRRd protocol error handling (timeouts, empty responses)

**Non-Goals:**
- Not replacing the IRRd protocol — RADB, ARIN, ALTDB, NTTCOM stay on IRRd
- Not adding route-set or filter-set queries — AS-SET expansion is sufficient
- Not modifying the RPKI client or merge/aggregate logic beyond the ASN scoping change
- Not adding persistent connections for text whois (each query opens a fresh TCP connection per RFC)

## Decisions

1. **Dual protocol dispatch in fetcher**
   - `IRR_DATABASES` restructured from flat `Dict[str, Tuple[str, int]]` to `Dict[str, IRRServerConfig]` with a `protocol` field
   - `"irrd"` → `IRRdClient` (existing code path)
   - `"rpsl_whois"` → `RPSLWhoisClient` (new)
   - Alternative considered: auto-detect protocol on connect by sending `!!` first. Rejected because it adds latency and complexity — the protocol is a known property of each server.

2. **Client interface for AS-SET expansion**
   - Both `IRRdClient` and `RPSLWhoisClient` implement a common informal interface with methods for route queries and set expansion
   - `IRRdClient`: `get_routes_v4(asn)`, `get_routes_v6(asn)`, `get_set_members(set_name)`
   - `RPSLWhoisClient`: `get_routes_for_asn(asn)` returns `(v4_list, v6_list)`, `get_as_set_members(set_name)` returns member list
   - The `_expand_as_set_member` method in `IRRFetcher` is adapted to accept either client by duck-typing (e.g., wrapping `RPSLWhoisClient.get_routes_for_asn` into separate v4/v6 calls)

3. **Text whois connection lifecycle**
   - Unlike IRRd which maintains a persistent connection with `!!` multi-query mode, text whois servers close the connection after each query
   - `RPSLWhoisClient` opens a fresh TCP connection per `get_routes_for_asn` call
   - This is slightly slower (+1 RTT per query) but simpler and matches how whois clients work
   - The fetcher already parallelizes per-database queries, so the extra latency is bounded

4. **RPKI-only ASN scoping using union of IRR ASNs + AS-SET member ASNs**
   - `FetchResult` gains `as_set_member_asns: Set[int]` — populated by collecting all ASNs from AS-SET expansion across all databases
   - `PrefixMerger.merge()` accepts `as_set_member_asns` parameter
   - The RPKI-only filter uses `irr_asns | as_set_member_asns` instead of `irr_asns` alone
   - Alternative considered: querying RPKI for ALL downstream ASNs without scoping. Rejected — would import all ~935k global ROAs.

5. **LEVEL3 removal**
   - `rr.level3.net` has been unreachable since testing began
   - Each connection attempt adds 15s to the fetch cycle (connection timeout)
   - Delete the entry entirely rather than commenting out or handling specially

## Risks / Trade-offs

1. **New failure modes from text whois** → Servers may return malformed RPSL objects, unpredictable error codes, or rate-limit responses. `RPSLWhoisClient` treats any response without `route:`/`route6:` lines as "no data" — same graceful degradation as IRRd's `D` response.
2. **Duplicate routes across protocols** → Many prefixes are registered in both RIPE (text whois) and RADB (IRRd). The fetcher already deduplicates by key `(prefix, asn)` in `fetch_asn().all_prefixes` dict.
3. **AS-SET member explosion** → A deeply nested AS-SET could produce hundreds of member ASNs, triggering RPKI queries for many ASNs. The scoping is still bounded — RPKI ROAs are fetched once via `get_vrps()` and filtered by the union set. No per-ASN RPKI queries.
4. **Text whois servers are slower** → RIPE's whois server can take 2-5s for large route queries. The 10s `_command_timeout` should be sufficient, but may need tuning. Mitigation: the fetcher runs all 8 DBs in parallel, so the total cycle time approximates the slowest single query.