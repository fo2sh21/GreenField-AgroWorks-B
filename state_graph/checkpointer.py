"""Shared checkpointer factory for all state graphs.

Uses LangGraph's SqliteSaver (sync) and AsyncSqliteSaver (async) to persist
checkpoint data (state after every node) in a dedicated SQLite database.
Each graph run is identified by ``thread_id`` (UUID) passed through
``config["configurable"]``.

Graphs use the *inside* pattern — they create their own checkpointer
internally via ``get_sync_checkpointer()`` so callers don't need to pass it.
Runner/tests can still override by passing an explicit checkpointer.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from typing import AsyncIterator

try:
    from langgraph.checkpoint.sqlite import SqliteSaver  # type: ignore
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver  # type: ignore

    _HAS_SQLITE = True
except Exception:  # langgraph-checkpoint-sqlite not installed
    try:
        from langgraph.checkpoint.memory import InMemorySaver as SqliteSaver  # type: ignore
    except Exception:
        SqliteSaver = None  # type: ignore

    AsyncSqliteSaver = None  # type: ignore
    _HAS_SQLITE = False

_DB_PATH = os.environ.get("GREENFIELD_CHECKPOINT_DB") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "db",
    "checkpoints.db",
)

# Ensure the db directory exists
os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)


def get_sync_checkpointer():
    """Sync checkpointer for use *inside* graph definitions."""
    if _HAS_SQLITE and SqliteSaver is not None:
        try:
            conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
            return SqliteSaver(conn)
        except Exception:
            pass
    # fallback: no persistence — graphs will compile without checkpoint/interrupt
    return None


@asynccontextmanager
async def get_checkpointer():
    """Async checkpointer for runner/tests that want an explicit context."""
    if _HAS_SQLITE and AsyncSqliteSaver is not None:
        try:
            async with AsyncSqliteSaver.from_conn_string(_DB_PATH) as saver:
                yield saver
                return
        except Exception:
            pass
    # fallback: no persistence
    yield None
