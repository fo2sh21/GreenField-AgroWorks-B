"""Shared helpers used by all three graph node modules.

Centralises MCP tool calls, DB access, and LLM access so that
``nodes.py``, ``nodes2.py``, and ``nodes3.py`` do not duplicate
boilerplate.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from langchain_core.runnables import RunnableConfig

# ── MCP tool calls ──────────────────────────────────────────────────────


async def mcp_call(config: RunnableConfig, tool_name: str, args: dict) -> Any:
    """Call an MCP tool via the MCPClient passed through ``config``."""
    client = (config.get("configurable") or {}).get("mcp_client")
    if client is None:
        raise RuntimeError(
            "No MCPClient in config. Pass via "
            'config={"configurable": {"mcp_client": client}}.'
        )
    return await client.call_tool(tool_name, args)


# ── Direct DB access (used by supervisor / query nodes) ─────────────────


def get_db(config: RunnableConfig | None = None) -> sqlite3.Connection:
    """Return a *synchronous* SQLite connection to the main GreenField DB.

    Graph nodes that need raw SQL (e.g. the Graph-2 supervisor querying
    available fields) use this instead of going through the MCP server.
    """
    db_path: str | None = None
    if config is not None:
        db_path = (config.get("configurable") or {}).get("db_path")
    if db_path is None:
        db_path = os.environ.get(
            "GREENFIELD_DB_PATH"
        ) or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "greenfield.db",
        )
    return sqlite3.connect(db_path)


def create_ticket(
    config: RunnableConfig,
    graph_id: str,
    run_id: str,
    title: str,
    description: str,
    priority: str = "normal",
) -> int:
    """Insert a row into the Tickets table.  Returns the new ``ticket_id``."""
    conn = get_db(config)
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "INSERT INTO Tickets "
        "(graph_id, run_id, status, priority, title, description, created_at, updated_at) "
        "VALUES (?, ?, 'open', ?, ?, ?, ?, ?)",
        (graph_id, run_id, priority, title, description, now, now),
    )
    conn.commit()
    ticket_id = cur.lastrowid
    conn.close()
    return ticket_id


def create_hitl_task(
    config: RunnableConfig,
    graph_id: str,
    run_id: str,
    node_name: str,
    task_type: str,
    payload: dict,
) -> int:
    """Insert a row into HITLTasks.  Returns the new ``task_id``."""
    import json

    conn = get_db(config)
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "INSERT INTO HITLTasks "
        "(graph_id, run_id, node_name, task_type, payload, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, 'pending', ?)",
        (graph_id, run_id, node_name, task_type, json.dumps(payload), now),
    )
    conn.commit()
    task_id = cur.lastrowid
    conn.close()
    return task_id


def complete_hitl_task(
    config: RunnableConfig,
    task_id: int,
    decision: str,
    decision_note: str = "",
) -> None:
    """Mark an HITLTask as completed with the human's decision."""
    conn = get_db(config)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "UPDATE HITLTasks SET status='completed', decision=?, decision_note=?, completed_at=? "
        "WHERE task_id=?",
        (decision, decision_note, now, task_id),
    )
    conn.commit()
    conn.close()


def insert_conversation(
    config: RunnableConfig,
    run_id: str,
    graph_id: str,
    role: str,
    content: str,
) -> None:
    """Append a message to the Conversations table."""
    conn = get_db(config)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO Conversations (run_id, graph_id, role, content, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (run_id, graph_id, role, content, now),
    )
    conn.commit()
    conn.close()


# ── LLM access ──────────────────────────────────────────────────────────


def get_llm(config: RunnableConfig | None = None):
    """Return the LLM client from config, falling back to ``config.get_llm_client()``."""
    if config is not None:
        llm = (config.get("configurable") or {}).get("llm_client")
        if llm is not None:
            return llm
    from config import get_llm_client
    return get_llm_client()
