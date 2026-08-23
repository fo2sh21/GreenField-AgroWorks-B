"""Periodic consolidation over episodic memory.

This is intentionally a separate pass from the promote-or-drop router.
It handles updates, versioning, expiration, and conflict resolution for
facts extracted from episodic memory, persisting them as semantic
knowledge in the ConsolidatedFacts table.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Episode:
    id: str
    key: str
    value: str
    timestamp: datetime
    source: str
    expires_at: datetime | None = None


@dataclass
class ConsolidatedFact:
    key: str
    value: str
    version: int = 1
    active: bool = True
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    history: list[dict[str, Any]] = field(default_factory=list)


def _resolve_conflict(existing_value: str, existing_last_updated: datetime, episode: Episode) -> tuple[str, str]:
    if existing_value == episode.value:
        return existing_value, "no-change"

    if episode.timestamp > existing_last_updated:
        return episode.value, "conflict-resolved-newer-episode"

    return existing_value, "conflict-resolved-existing"


def _load_existing_fact(cursor: sqlite3.Cursor, key: str) -> dict | None:
    cursor.execute(
        "SELECT fact_key, fact_value, version, active, last_updated, source "
        "FROM ConsolidatedFacts WHERE fact_key = ?",
        (key,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return {
        "fact_key": row[0],
        "fact_value": row[1],
        "version": row[2],
        "active": bool(row[3]),
        "last_updated": row[4],
        "source": row[5],
    }


def _upsert_fact(
    cursor: sqlite3.Cursor,
    key: str,
    value: str,
    source: str,
    version: int,
    last_updated_iso: str,
    created_at_iso: str,
) -> None:
    cursor.execute(
        "INSERT INTO ConsolidatedFacts (fact_key, fact_value, version, active, last_updated, source, created_at) "
        "VALUES (?, ?, ?, 1, ?, ?, ?) "
        "ON CONFLICT(fact_key) DO UPDATE SET "
        "fact_value = excluded.fact_value, version = excluded.version, "
        "active = 1, last_updated = excluded.last_updated, source = excluded.source",
        (key, value, version, last_updated_iso, source, created_at_iso),
    )


def _record_history(
    cursor: sqlite3.Cursor,
    key: str,
    status: str,
    value: str | None,
    previous_value: str | None,
    source: str,
    resolution: str,
    now_iso: str,
) -> None:
    cursor.execute(
        "INSERT INTO FactHistory (fact_key, status, value, previous_value, source, resolution, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (key, status, value, previous_value, source, resolution, now_iso),
    )


def run_periodic_consolidation(
    conn: sqlite3.Connection,
    now: datetime | None = None,
    max_age_days: int = 90,
) -> dict[str, Any]:
    """Run a periodic consolidation pass over episodic episodes.

    Reads episodes from the EpisodicMemory table, produces consolidated
    facts in the ConsolidatedFacts table, and records history in FactHistory.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    cursor = conn.cursor()
    trace: list[str] = []
    facts_created = 0
    facts_updated = 0

    cursor.execute(
        "SELECT id, session_id, role, content, source, created_at "
        "FROM EpisodicMemory "
        "WHERE (expires_at IS NULL OR expires_at > ?) "
        "AND created_at > ? "
        "ORDER BY id ASC",
        (now_iso, (now - __import__('datetime').timedelta(days=max_age_days)).isoformat()),
    )
    episodes_raw = cursor.fetchall()

    episodes: list[Episode] = []
    for row in episodes_raw:
        try:
            ts = datetime.fromisoformat(row[5])
        except (ValueError, TypeError):
            ts = now
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        session = row[1]
        episodes.append(Episode(
            id=str(row[0]),
            key=f"session:{session}",
            value=row[3],
            timestamp=ts,
            source=row[4] or "episodic",
        ))

    for episode in episodes:
        existing = _load_existing_fact(cursor, episode.key)
        ep_ts_iso = episode.timestamp.isoformat()

        if existing is None:
            _upsert_fact(cursor, episode.key, episode.value, episode.source, 1, ep_ts_iso, now_iso)
            _record_history(cursor, episode.key, "created", episode.value, None, episode.source, "new-fact", now_iso)
            facts_created += 1
            trace.append(f"created fact '{episode.key}' = '{episode.value}' (v1)")
            continue

        if not existing["active"]:
            _upsert_fact(cursor, episode.key, episode.value, episode.source, existing["version"] + 1, ep_ts_iso, now_iso)
            _record_history(cursor, episode.key, "reactivated", episode.value, existing["fact_value"], episode.source, "reactivated-from-episode", now_iso)
            facts_updated += 1
            trace.append(f"reactivated fact '{episode.key}' = '{episode.value}' (v{existing['version'] + 1})")
            continue

        try:
            last_updated = datetime.fromisoformat(existing["last_updated"])
        except (ValueError, TypeError):
            last_updated = now

        if last_updated.tzinfo is None:
            last_updated = last_updated.replace(tzinfo=timezone.utc)
        if episode.timestamp.tzinfo is None:
            episode.timestamp = episode.timestamp.replace(tzinfo=timezone.utc)

        new_value, resolution = _resolve_conflict(existing["fact_value"], last_updated, episode)

        if resolution == "no-change":
            trace.append(f"no-change for '{episode.key}'")
            continue

        new_version = existing["version"] + 1
        _upsert_fact(cursor, episode.key, new_value, episode.source, new_version, ep_ts_iso, now_iso)
        _record_history(
            cursor, episode.key, "superseded", new_value, existing["fact_value"],
            episode.source, resolution, now_iso,
        )
        facts_updated += 1
        trace.append(
            f"conflict on '{episode.key}': '{existing['fact_value']}' -> '{new_value}' "
            f"(v{new_version}, {resolution})"
        )

    conn.commit()

    return {
        "facts_created": facts_created,
        "facts_updated": facts_updated,
        "episodes_processed": len(episodes),
        "trace": trace,
    }
