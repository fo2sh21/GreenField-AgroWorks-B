import os
import sqlite3
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.tools_reads import (
    store_episodic_memory,
    fetch_episodic_memory,
    cleanup_episodic_memory,
)

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS EpisodicMemory (
    id INTEGER PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    source TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT
);
"""


def _make_cursor():
    conn = sqlite3.connect(":memory:")
    conn.execute(TABLE_SQL)
    conn.commit()
    return conn.cursor()


class StoreEpisodicMemoryTests(unittest.TestCase):
    def test_store_and_fetch_by_session(self):
        cursor = _make_cursor()
        result = store_episodic_memory({
            "session_id": "test_s1",
            "role": "user",
            "content": "Applied herbicide to field f1",
            "source": "test",
        }, cursor)
        self.assertTrue(result["stored"])

        fetched = fetch_episodic_memory({"session_id": "test_s1"}, cursor)
        self.assertEqual(fetched["count"], 1)
        self.assertIn("herbicide", fetched["memories"][0]["content"])

    def test_fetch_cross_session(self):
        cursor = _make_cursor()
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "compliance issue on f1", "source": "test"}, cursor)
        store_episodic_memory({"session_id": "s2", "role": "user", "content": "compliance issue on f2", "source": "test"}, cursor)

        session_fetch = fetch_episodic_memory({"session_id": "s1", "scope": "session"}, cursor)
        self.assertEqual(session_fetch["count"], 1)

        all_fetch = fetch_episodic_memory({"scope": "all"}, cursor)
        self.assertEqual(all_fetch["count"], 2)

    def test_fetch_with_query_filter(self):
        cursor = _make_cursor()
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "herbicide applied to f1", "source": "test"}, cursor)
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "fungicide applied to f2", "source": "test"}, cursor)

        result = fetch_episodic_memory({"session_id": "s1", "query": "herbicide"}, cursor)
        self.assertEqual(result["count"], 1)
        self.assertIn("herbicide", result["memories"][0]["content"])

    def test_fetch_respects_limit(self):
        cursor = _make_cursor()
        for i in range(10):
            store_episodic_memory({"session_id": "s1", "role": "user", "content": f"memory {i}", "source": "test"}, cursor)
        result = fetch_episodic_memory({"session_id": "s1", "limit": 3}, cursor)
        self.assertEqual(result["count"], 3)

    def test_fetch_excludes_expired(self):
        cursor = _make_cursor()
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "active memory", "source": "test", "expires_at": "2099-12-31"}, cursor)
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "expired memory", "source": "test", "expires_at": "2020-01-01"}, cursor)

        result = fetch_episodic_memory({"session_id": "s1"}, cursor)
        self.assertEqual(result["count"], 1)
        self.assertIn("active", result["memories"][0]["content"])

    def test_cleanup_deletes_by_session(self):
        cursor = _make_cursor()
        store_episodic_memory({"session_id": "s1", "role": "user", "content": "mem1", "source": "test"}, cursor)
        store_episodic_memory({"session_id": "s2", "role": "user", "content": "mem2", "source": "test"}, cursor)

        result = cleanup_episodic_memory({"session_id": "s1"}, cursor)
        self.assertEqual(result["deleted_count"], 1)

        remaining = fetch_episodic_memory({"scope": "all"}, cursor)
        self.assertEqual(remaining["count"], 1)

    def test_cleanup_requires_filter(self):
        cursor = _make_cursor()
        result = cleanup_episodic_memory({}, cursor)
        self.assertEqual(result["deleted_count"], 0)
        self.assertIn("error", result)

    def test_schema_validation_rejects_empty_content(self):
        cursor = _make_cursor()
        result = store_episodic_memory({"session_id": "s1", "role": "user", "content": "", "source": "test"}, cursor)
        self.assertFalse(result["stored"])
        self.assertIn("error", result)

    def test_schema_validation_rejects_invalid_role(self):
        cursor = _make_cursor()
        result = store_episodic_memory({"session_id": "s1", "role": "invalid_role", "content": "test", "source": "test"}, cursor)
        self.assertFalse(result["stored"])
        self.assertIn("error", result)

    def test_schema_validation_rejects_long_content(self):
        cursor = _make_cursor()
        result = store_episodic_memory({
            "session_id": "s1",
            "role": "user",
            "content": "x" * 10001,
            "source": "test",
        }, cursor)
        self.assertFalse(result["stored"])


if __name__ == "__main__":
    unittest.main()
