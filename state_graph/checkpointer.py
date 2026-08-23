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

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

_DB_PATH = os.environ.get("GREENFIELD_CHECKPOINT_DB") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "db",
    "checkpoints.db",
)

# Ensure the db directory exists
os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)


def get_sync_checkpointer() -> SqliteSaver:
    """Sync checkpointer for use *inside* graph definitions."""
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    return SqliteSaver(conn)


@asynccontextmanager
async def get_checkpointer() -> AsyncIterator[AsyncSqliteSaver]:
    """Async checkpointer for runner/tests that want an explicit context."""
    async with AsyncSqliteSaver.from_conn_string(_DB_PATH) as saver:
        yield saver
