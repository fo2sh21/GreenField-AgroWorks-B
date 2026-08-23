"""Legacy consolidation tests — now superseded by test_consolidation_db.py.

These tests are kept as a quick smoke test for the in-memory Episode
dataclass and the _resolve_conflict function.
"""
import unittest
from datetime import datetime, timezone

from memory.consolidation import Episode, ConsolidatedFact, _resolve_conflict


class ConsolidationConflictResolutionTests(unittest.TestCase):
    def test_newer_episode_wins(self):
        fact = ConsolidatedFact(key="k", value="old", last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc))
        episode = Episode(id="1", key="k", value="new", timestamp=datetime(2024, 6, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "new")
        self.assertIn("newer", resolution)

    def test_existing_wins_when_older_episode(self):
        fact = ConsolidatedFact(key="k", value="current", last_updated=datetime(2024, 6, 1, tzinfo=timezone.utc))
        episode = Episode(id="1", key="k", value="old", timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "current")
        self.assertIn("existing", resolution)

    def test_same_value_is_no_change(self):
        fact = ConsolidatedFact(key="k", value="same", last_updated=datetime(2024, 1, 1, tzinfo=timezone.utc))
        episode = Episode(id="1", key="k", value="same", timestamp=datetime(2024, 6, 1, tzinfo=timezone.utc), source="test")
        value, resolution = _resolve_conflict(fact.value, fact.last_updated, episode)
        self.assertEqual(value, "same")
        self.assertEqual(resolution, "no-change")


if __name__ == "__main__":
    unittest.main()
