"""Shared checkpointer factory for all state graphs.

Uses LangGraph's AsyncSqliteSaver to persist checkpoint data (state after
every node) in a dedicated SQLite database.  Each graph run is identified
by a ``thread_id`` (UUID) passed through ``config["configurable"]``.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

_DB_PATH = os.environ.get("GREENFIELD_CHECKPOINT_DB") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "db",
    "checkpoints.db",
)

# Ensure the db directory exists
os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)


@asynccontextmanager
async def get_checkpointer() -> AsyncIterator[AsyncSqliteSaver]:
    """Return an async SQLite checkpointer as a context manager."""
    async with AsyncSqliteSaver.from_conn_string(_DB_PATH) as saver:
        yield saver
