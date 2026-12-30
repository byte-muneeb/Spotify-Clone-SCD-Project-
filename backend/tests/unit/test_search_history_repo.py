"""Unit tests for RLS-scoped SearchHistoryRepository CRUD."""

import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from backend.app.core.exceptions import NotFoundError, ValidationError
from backend.app.repositories.search_history_repo import (
    SearchHistoryRepository,
)
from backend.app.repositories.supabase_client import SupabaseClientFactory


class TestSearchHistoryRepository(unittest.TestCase):
    """Verify user-scoped CRUD, validation, and bounds."""

    def setUp(self) -> None:
        """Build repository over a mocked client factory."""
        self.factory = MagicMock(spec=SupabaseClientFactory)
        self.client = MagicMock()
        self.factory.for_user.return_value = self.client
        self.repo = SearchHistoryRepository(self.factory)
        self.table = self.client.table.return_value
        self.uid = uuid4()

    def tearDown(self) -> None:
        """Service role must never be used for search history."""
        self.factory.for_catalog_admin.assert_not_called()

    def test_list_recent_uses_user_client_and_caps_limit(self) -> None:
        """list_recent forwards the caller JWT and bounds the page size."""
        rows = [{"id": "1", "query": "lofi", "created_at": "2026-01-01"}]
        chain = self.table.select.return_value.order.return_value
        chain.limit.return_value.execute.return_value = MagicMock(data=rows)
        self.assertEqual(self.repo.list_recent("jwt", limit=999), rows)
        self.factory.for_user.assert_called_once_with("jwt")
        self.client.table.assert_called_with("search_history")
        chain.limit.assert_called_once_with(50)

    def test_record_trims_dedups_and_inserts(self) -> None:
        """Queries are trimmed; older duplicates are removed first."""
        self.repo.record_query("jwt", self.uid, "  lofi beats  ")
        del_chain = self.table.delete.return_value.eq.return_value
        del_chain.eq.assert_called_once_with("query", "lofi beats")
        self.table.insert.assert_called_once_with(
            {"user_id": str(self.uid), "query": "lofi beats"}
        )

    def test_record_rejects_empty_and_overlong_queries(self) -> None:
        """Invalid queries fail before any database access."""
        for bad in ("", "   ", "x" * 121):
            with self.assertRaises(ValidationError):
                self.repo.record_query("jwt", self.uid, bad)
        self.factory.for_user.assert_not_called()

    def test_delete_entry_and_clear_all(self) -> None:
        """Single delete 404s when RLS hides the row; clear is user-keyed."""
        entry = uuid4()
        eq = self.table.delete.return_value.eq.return_value
        eq.execute.return_value = MagicMock(data=[])
        with self.assertRaises(NotFoundError):
            self.repo.delete_entry("jwt", entry)
        eq.execute.return_value = MagicMock(data=[{"id": str(entry)}])
        self.repo.delete_entry("jwt", entry)
        self.table.delete.return_value.eq.assert_called_with("id", str(entry))
        self.repo.clear_all("jwt", self.uid)
        self.table.delete.return_value.eq.assert_called_with(
            "user_id", str(self.uid)
        )


if __name__ == "__main__":
    unittest.main()
