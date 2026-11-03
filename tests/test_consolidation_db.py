import os
import sqlite3
import unittest
from datetime import datetime, timezone, timedelta

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.consolidation import run_periodic_consolidation, _resolve_conflict, ConsolidatedFact

MIGRATION_SQL = [
    """CREATE TABLE IF NOT EXISTS EpisodicMemory (
        id INTEGER PRIMARY KEY,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        source TEXT NOT NULL,
        created_at TEXT NOT NULL,
        expires_at TEXT
    )""",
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


def _make_conn():
    conn = sqlite3.connect(":memory:")
    for sql in MIGRATION_SQL:
        conn.execute(sql)
    conn.commit()
    return conn


class ConsolidationConflictTests(unittest.TestCase):
    def test_resolve_conflict_newer_episode_wins(self):
        fact = ConsolidatedFact(key="k", value="old", last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc))
        from memory.consolidation import Episode
        episode = Episode(id="1", key="k", value="new", timestamp=datetime(2024, 6, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "new")
        self.assertEqual(resolution, "conflict-resolved-newer-episode")

    def test_resolve_conflict_existing_wins(self):
        fact = ConsolidatedFact(key="k", value="current", last_updated=datetime(2024, 6, 1, tzinfo=timezone.utc))
        from memory.consolidation import Episode
        episode = Episode(id="1", key="k", value="old", timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "current")
        self.assertEqual(resolution, "conflict-resolved-existing")

    def test_resolve_conflict_same_value(self):
        fact = ConsolidatedFact(key="k", value="same", last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc))
        from memory.consolidation import Episode
        episode = Episode(id="1", key="k", value="same", timestamp=datetime(2024, 6, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "same")
        self.assertEqual(resolution, "no-change")


class ConsolidationDBTests(unittest.TestCase):
    def test_creates_new_fact(self):
        conn = _make_conn()
        now = datetime(2024, 6, 1, tzinfo=timezone.utc)
        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at) "
            "VALUES ('s1', 'user', 'REI is 48 hours', 'field-report', '2024-05-01')",
        )
        conn.commit()

        result = run_periodic_consolidation(conn, now=now, max_age_days=90)
        self.assertEqual(result["facts_created"], 1)

        cursor = conn.cursor()
        cursor.execute("SELECT fact_key, fact_value, version FROM ConsolidatedFacts")
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[2], 1)

    def test_version_increments_on_conflict(self):
        conn = _make_conn()
        now = datetime(2024, 6, 1, tzinfo=timezone.utc)

        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at) "
            "VALUES ('s1', 'user', 'REI is 48 hours', 'report-1', '2024-05-01')",
        )
        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at) "
            "VALUES ('s1', 'user', 'REI is 72 hours', 'report-2', '2024-05-15')",
        )
        conn.commit()

        result = run_periodic_consolidation(conn, now=now, max_age_days=90)
        self.assertEqual(result["facts_updated"], 1)

        cursor = conn.cursor()
        cursor.execute("SELECT version, fact_value FROM ConsolidatedFacts LIMIT 1")
        row = cursor.fetchone()
        self.assertEqual(row[0], 2)
        self.assertEqual(row[1], "REI is 72 hours")

    def test_history_recorded(self):
        conn = _make_conn()
        now = datetime(2024, 6, 1, tzinfo=timezone.utc)

        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at) "
            "VALUES ('s1', 'user', 'REI is 48 hours', 'report-1', '2024-05-01')",
        )
        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at) "
            "VALUES ('s1', 'user', 'REI is 72 hours', 'report-2', '2024-05-15')",
        )
        conn.commit()

        run_periodic_consolidation(conn, now=now, max_age_days=90)

        cursor = conn.cursor()
        cursor.execute("SELECT status, resolution FROM FactHistory")
        rows = cursor.fetchall()
        statuses = [r[0] for r in rows]
        self.assertIn("created", statuses)
        self.assertIn("superseded", statuses)

    def test_expires_excluded(self):
        conn = _make_conn()
        now = datetime(2024, 6, 1, tzinfo=timezone.utc)

        conn.execute(
            "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at, expires_at) "
            "VALUES ('s1', 'user', 'expired memory', 'test', '2024-05-01', '2024-01-01')",
        )
        conn.commit()

        result = run_periodic_consolidation(conn, now=now, max_age_days=90)
        self.assertEqual(result["episodes_processed"], 0)


if __name__ == "__main__":
    unittest.main()
