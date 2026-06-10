from unittest.mock import AsyncMock, MagicMock
import pytest
from datetime import datetime

from irr_daemon.sync.history import record_prefix_changes
from irr_daemon.merge.aggregate import AggregatedPrefix
from irr_daemon.merge.merger import MergedPrefix


class _AsyncCM:
    def __init__(self, return_value):
        self.return_value = return_value
    async def __aenter__(self):
        return self.return_value
    async def __aexit__(self, *args):
        return None


@pytest.fixture
def mock_conn():
    conn = MagicMock()
    conn.execute = AsyncMock()
    conn.fetch = AsyncMock()
    conn.fetchrow = AsyncMock()
    return conn


@pytest.fixture
def sync_run_id():
    return 42


def _old_row(prefix: str, origin_asn: int, ip_version: int = 4,
             irr_sources: str = "RADB", rpki_status: str = "Valid"):
    return {
        "prefix": prefix,
        "origin_asn": origin_asn,
        "ip_version": ip_version,
        "irr_sources": irr_sources,
        "rpki_status": rpki_status,
    }


class TestRecordPrefixChanges:
    async def test_adds_new_prefix(self, mock_conn, sync_run_id):
        aggregated = [
            AggregatedPrefix(prefix="198.51.100.0/24", origin_asn=65000, ip_version=4, irr_sources={"RADB"}),
        ]
        old_prefixes = []
        dropped = []

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 1
        assert removed == 0
        insert_calls = [
            c for c in mock_conn.execute.call_args_list
            if "INSERT INTO prefix_history" in str(c)
        ]
        assert len(insert_calls) == 1
        assert "'added'" in str(insert_calls[0])

    async def test_removes_prefix(self, mock_conn, sync_run_id):
        aggregated = []
        old_prefixes = [
            _old_row("198.51.100.0/24", 65000),
        ]
        dropped = []

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 1
        mock_conn.execute.assert_any_call(
            "DELETE FROM prefixes WHERE asn_id = $1 AND prefix = $2 AND origin_asn = $3",
            1, "198.51.100.0/24", 65000,
        )

    async def test_only_deletes_specific_origin_asn(self, mock_conn, sync_run_id):
        aggregated = [AggregatedPrefix(prefix="198.51.100.0/24", origin_asn=65001, ip_version=4, irr_sources={"RADB"})]
        old_prefixes = [
            _old_row("198.51.100.0/24", 65000),
            _old_row("198.51.100.0/24", 65001),
        ]
        dropped = []

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 1
        delete_calls = [
            c for c in mock_conn.execute.call_args_list
            if "DELETE FROM prefixes" in str(c)
        ]
        assert len(delete_calls) == 1
        assert delete_calls[0][0][3] == 65000

    async def test_dropped_skips_if_previously_dropped(self, mock_conn, sync_run_id):
        aggregated = []
        old_prefixes = []
        dropped = [
            MergedPrefix(prefix="10.0.0.0/8", origin_asn=65000, ip_version=4,
                         irr_sources={"RADB"}, drop_reason="bogon"),
        ]
        mock_conn.fetch.return_value = [
            {"prefix": "10.0.0.0/8", "origin_asn": 65000, "action": "dropped"},
        ]

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 0
        insert_calls = [
            c for c in mock_conn.execute.call_args_list
            if "INSERT INTO prefix_history" in str(c)
        ]
        assert len(insert_calls) == 0

    async def test_dropped_inserts_if_transitioning_from_valid(self, mock_conn, sync_run_id):
        aggregated = []
        old_prefixes = []
        dropped = [
            MergedPrefix(prefix="10.0.0.0/8", origin_asn=65000, ip_version=4,
                         irr_sources={"RADB"}, rpki_status="Invalid", drop_reason="RPKI Invalid"),
        ]
        mock_conn.fetch.return_value = [
            {"prefix": "10.0.0.0/8", "origin_asn": 65000, "action": "added"},
        ]

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 0
        insert_calls = [
            c for c in mock_conn.execute.call_args_list
            if "INSERT INTO prefix_history" in str(c)
            and "'dropped'" in str(c)
        ]
        assert len(insert_calls) == 1
        assert insert_calls[0][0][1] == 1
        assert insert_calls[0][0][2] == "10.0.0.0/8"
        assert insert_calls[0][0][3] == 65000

    async def test_dropped_inserts_if_no_prior_history(self, mock_conn, sync_run_id):
        aggregated = []
        old_prefixes = []
        dropped = [
            MergedPrefix(prefix="192.0.2.0/24", origin_asn=65000, ip_version=4,
                         irr_sources={"RIPE"}, drop_reason="excluded"),
        ]
        mock_conn.fetch.return_value = []

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 0
        mock_conn.execute.assert_called_once()

    async def test_unchanged_prefixes_do_nothing(self, mock_conn, sync_run_id):
        aggregated = [
            AggregatedPrefix(prefix="198.51.100.0/24", origin_asn=65000, ip_version=4, irr_sources={"RADB"}),
        ]
        old_prefixes = [
            _old_row("198.51.100.0/24", 65000),
        ]
        dropped = []

        added, removed = await record_prefix_changes(
            mock_conn, 1, sync_run_id, aggregated, dropped, old_prefixes
        )

        assert added == 0
        assert removed == 0
        insert_calls = [
            c for c in mock_conn.execute.call_args_list
            if "INSERT INTO prefix_history" in str(c)
        ]
        assert len(insert_calls) == 0