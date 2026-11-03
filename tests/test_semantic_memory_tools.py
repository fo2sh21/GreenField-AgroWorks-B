import os
import sqlite3
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.tools_reads import (
    query_semantic_memory,
    store_semantic_memory,
)

MIGRATION_SQL = [
    """CREATE TABLE IF NOT EXISTS ConsolidatedFacts (
        id INTEGER PRIMARY KEY,
        fact_key TEXT NOT NULL UNIQUE,
        fact_value TEXT NOT NULL,
        version INTEGER NOT NULL DEFAULT 1,
        active INTEGER NOT NULL DEFAULT 1,
        last_updated TEXT NOT NULL,
        source TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS FactHistory (
        id INTEGER PRIMARY KEY,
        fact_key TEXT NOT NULL,
        status TEXT NOT NULL,
        value TEXT,
        previous_value TEXT,
        source TEXT,
        resolution TEXT,
        created_at TEXT NOT NULL
    )""",
]


def _make_cursor():
    conn = sqlite3.connect(":memory:")
    for sql in MIGRATION_SQL:
        conn.execute(sql)
    conn.commit()
    return conn.cursor()


class SemanticMemoryTests(unittest.TestCase):
    def test_store_and_query(self):
        cursor = _make_cursor()
        result = store_semantic_memory({
            "key": "chemical:herbicide_x:rei",
            "value": "REI 48h",
            "source": "consolidation",
        }, cursor)
        self.assertTrue(result["stored"])
        self.assertEqual(result["version"], 1)

        queried = query_semantic_memory({"query": "rei"}, cursor)
        self.assertEqual(queried["count"], 1)
        self.assertEqual(queried["facts"][0]["key"], "chemical:herbicide_x:rei")

    def test_version_increments_on_update(self):
        cursor = _make_cursor()
        store_semantic_memory({"key": "k1", "value": "v1", "source": "s1"}, cursor)
        result = store_semantic_memory({"key": "k1", "value": "v2", "source": "s2"}, cursor)
        self.assertEqual(result["version"], 2)

        queried = query_semantic_memory({"query": "k1"}, cursor)
        self.assertEqual(queried["facts"][0]["version"], 2)
        self.assertEqual(queried["facts"][0]["value"], "v2")

    def test_unchanged_value(self):
        cursor = _make_cursor()
        store_semantic_memory({"key": "k1", "value": "v1", "source": "s1"}, cursor)
        result = store_semantic_memory({"key": "k1", "value": "v1", "source": "s2"}, cursor)
        self.assertTrue(result.get("unchanged", False))

    def test_query_filters_inactive(self):
        cursor = _make_cursor()
        store_semantic_memory({"key": "k1", "value": "v1", "source": "s1"}, cursor)
        cursor.execute("UPDATE ConsolidatedFacts SET active = 0 WHERE fact_key = 'k1'")
        cursor.connection.commit()

        queried = query_semantic_memory({"query": "k1"}, cursor)
        self.assertEqual(queried["count"], 0)

    def test_query_rejects_empty(self):
        cursor = _make_cursor()
        result = query_semantic_memory({"query": ""}, cursor)
        self.assertEqual(result["count"], 0)
        self.assertIn("error", result)

    def test_store_rejects_empty_key(self):
        cursor = _make_cursor()
        result = store_semantic_memory({"key": "", "value": "v", "source": "s"}, cursor)
        self.assertFalse(result["stored"])

    def test_history_recorded(self):
        cursor = _make_cursor()
        store_semantic_memory({"key": "k1", "value": "v1", "source": "s1"}, cursor)
        store_semantic_memory({"key": "k1", "value": "v2", "source": "s2"}, cursor)

        cursor.execute("SELECT status FROM FactHistory WHERE fact_key = 'k1'")
        rows = cursor.fetchall()
        statuses = [r[0] for r in rows]
        self.assertIn("created", statuses)
        self.assertIn("superseded", statuses)


if __name__ == "__main__":
    unittest.main()
