## 1. RPSL WhoIs Client

- [x] 1.1 Create `src/irr_daemon/irr/rpsl_client.py` with `RPSLWhoisClient` class supporting `connect()`, `disconnect()`, `get_routes_for_asn()`, and `get_as_set_members()`
- [x] 1.2 Implement response parsing: extract `route:` (v4) and `route6:` (v6) lines, skip `%` comment lines, handle `%ERROR:` gracefully
- [x] 1.3 Implement AS-SET member parsing: find `members:` attribute in `as-set:` objects, return comma-separated values
- [x] 1.4 Implement connection lifecycle: fresh TCP connection per query on port 43, 15s connect timeout, 10s command timeout
- [x] 1.5 Create `tests/test_rpsl_client.py` — mock TCP streams for all client methods including error cases

## 2. Server Classification & Protocol Dispatch

- [x] 2.1 Remove LEVEL3 (`rr.level3.net`) from `IRR_DATABASES` in `fetcher.py`
- [x] 2.2 Refactor `IRR_DATABASES` from `Dict[str, Tuple[str, int]]` to `Dict[str, IRRServerConfig]` with protocol field (`"irrd"` or `"rpsl_whois"`)
- [x] 2.3 Update `_query_single_db` in `fetcher.py` to dispatch to `IRRdClient` or `RPSLWhoisClient` based on protocol field

## 3. AS-SET Expansion for RPSL WhoIs

- [x] 3.1 Adapt `_expand_as_set_member` in `fetcher.py` to work with both `IRRdClient` (existing) and `RPSLWhoisClient` (new) via duck-typing / common interface
- [x] 3.2 Add `as_set_member_asns` field to `FetchResult` dataclass as `Set[int]`
- [x] 3.3 Populate `as_set_member_asns` during AS-SET expansion across all databases (both IRRd and RPSL whois)
- [x] 3.4 Ensure deduplication: same ASN from multiple databases appears once in the set

## 4. RPKI-Only Scoping Update

- [x] 4.1 Add `as_set_member_asns: Optional[Set[int]]` parameter to `PrefixMerger.merge()`
- [x] 4.2 Change RPKI-only filter from `k[1] in irr_asns` to `k[1] in (irr_asns | (as_set_member_asns or set()))`
- [x] 4.3 Update `SyncRunner.run_fetch_cycle()` to pass `fetch_result.as_set_member_asns` to `merger.merge()`

## 5. Tests

- [x] 5.1 Add test `test_merge_includes_rpki_only_for_as_set_member_asn` in `tests/test_merge.py` — ASN with RPKI ROA but no IRR routes included via `as_set_member_asns`
- [x] 5.2 Add test in `tests/test_merge.py` — ASN not in either `irr_asns` or `as_set_member_asns` excluded
- [x] 5.3 Update `tests/test_irr_fetcher.py` — verify `FetchResult.as_set_member_asns` populated from AS-SET expansion
- [x] 5.4 Update `tests/test_irr_fetcher.py` — verify RIPE uses `RPSLWhoisClient` and RADB uses `IRRdClient`

## 6. Verification

- [x] 6.1 Run existing test suite — all tests pass
- [x] 6.2 Rebuild Docker image (`docker compose up -d --build daemon`)
- [x] 6.3 Run end-to-end fetch cycle — verify RIPE/APNIC/AfriNIC/LACNIC now contribute prefixes
- [x] 6.4 Verify AS-SET member RPKI-only prefixes appear (e.g., `2401:f6a0::/32` for AS136739)
- [x] 6.5 Commit changes in logical groups