"""
Read-only tools (Person B). These are always available regardless of
role -- they back `check_field_status` and `get_inventory`, and their
schemas are what tools/list returns for a field_hand session.

Each schema uses real JSON Schema constraints, `required`, and
`additionalProperties: false` per the grading rubric -- no bare
dicts or **kwargs tools.
"""

import sqlite3
from datetime import date


AUTHENTICATE_SCHEMA = {
    "name": "authenticate",
    "description": (
        "Authenticate a session with a worker_id. Updates the session's "
        "role based on the worker's certification status. If role changes, "
        "sends a notification and tool list is updated."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "worker_id": {
                "type": "string",
                "description": "Worker identifier, e.g. 'w1' or '1'.",
            }
        },
        "required": ["worker_id"],
        "additionalProperties": False,
    },
}

CHECK_FIELD_STATUS_SCHEMA = {
    "name": "check_field_status",
    "description": (
        "Look up the current crop stage, last chemical treatment, and "
        "next required action for a single field. Read-only -- does not "
        "modify any records."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "field_id": {
                "type": "string",
                "pattern": "^f[0-9]+$",
                "description": "Field identifier, e.g. 'f1'.",
            }
        },
        "required": ["field_id"],
        "additionalProperties": False,
    },
}

GET_INVENTORY_SCHEMA = {
    "name": "get_inventory",
    "description": (
        "Return current on-hand quantity for a chemical, or all "
        "chemicals in inventory if chemical_id is omitted. Read-only."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "chemical_id": {
                "type": "string",
                "pattern": "^chem[0-9]+$",
                "description": "Optional. Restrict to a single chemical, e.g. 'chem2'.",
            }
        },
        "required": [],
        "additionalProperties": False,
    },
}

GENERATE_COMPLIANCE_REPORT_SCHEMA = {
    "name": "generate_compliance_report",
    "description": (
        "Generate a chemical-application compliance report for a buyer "
        "across a date range. Long-running: reports progress per field "
        "processed via notifications/progress."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "buyer_id": {"type": "string", "description": "Buyer identifier."},
            "start_date": {
                "type": "string",
                "format": "date",
                "description": "ISO date, inclusive, e.g. '2026-01-01'.",
            },
            "end_date": {
                "type": "string",
                "format": "date",
                "description": "ISO date, inclusive, e.g. '2026-07-01'.",
            },
        },
        "required": ["buyer_id", "start_date", "end_date"],
        "additionalProperties": False,
    },
}

UPDATE_INVENTORY_SCHEMA = {
    "name": "update_inventory",
    "description": (
        "Update the on-hand quantity for a chemical in inventory. "
        "Write tool -- requires certified applicator role. Use a "
        "negative quantity_delta to deduct stock after an approved "
        "application, positive to add stock. Read-back of the new "
        "quantity is returned."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "chemical_id": {
                "type": "string",
                "pattern": "^chem[0-9]+$",
                "description": "Chemical whose inventory to update, e.g. 'chem2'.",
            },
            "quantity_delta": {
                "type": "integer",
                "description": (
                    "Signed change to apply to quantity_on_hand, e.g. -10 "
                    "deducts 10 units."
                ),
            },
            "worker_id": {
                "type": "string",
                "description": "Certified worker authorizing the update, e.g. 'w2'.",
            },
            "reason": {
                "type": "string",
                "description": "Optional free-text reason for the adjustment.",
            },
        },
        "required": ["chemical_id", "quantity_delta", "worker_id"],
        "additionalProperties": False,
    },
}

REQUEST_PESTICIDE_APPLICATION_SCHEMA = {
    "name": "request_pesticide_application",
    "description": (
        "Request to apply a chemical pesticide to a field. Requires "
        "certified applicator role. Creates a Chemical_Applications record "
        "with Pending status, awaiting approval from a certified approver."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "field_id": {
                "type": "string",
                "pattern": "^f[0-9]+$",
                "description": "Field to apply chemical to, e.g. 'f1'.",
            },
            "chemical_id": {
                "type": "string",
                "pattern": "^chem[0-9]+$",
                "description": "Chemical to apply, e.g. 'chem1'.",
            },
            "worker_id": {
                "type": "string",
                "description": "Worker requesting application (must be certified applicator).",
            },
        },
        "required": ["field_id", "chemical_id", "worker_id"],
        "additionalProperties": False,
    },
}

STORE_EPISODIC_MEMORY_SCHEMA = {
    "name": "store_episodic_memory",
    "description": (
        "Persist an episodic memory from a conversation, event, or buffer overflow. "
        "Memories are stored with session scope and can optionally expire."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "session_id": {
                "type": "string",
                "description": "Session or run identifier, e.g. 'graph1_weeds_f1'.",
            },
            "role": {
                "type": "string",
                "enum": ["user", "assistant", "system", "any", "buffer_overflow"],
                "description": "Who or what produced this memory.",
            },
            "content": {
                "type": "string",
                "maxLength": 10000,
                "description": "The memory content to persist.",
            },
            "source": {
                "type": "string",
                "description": "Origin of the memory, e.g. 'graph1_approval', 'buffer_overflow'.",
            },
            "created_at": {
                "type": "string",
                "description": "ISO date string (YYYY-MM-DD). Defaults to today.",
            },
            "expires_at": {
                "type": "string",
                "description": "ISO date string (YYYY-MM-DD) after which this memory is stale. Null means never expires.",
            },
        },
        "required": ["session_id", "role", "content", "source"],
        "additionalProperties": False,
    },
}

FETCH_EPISODIC_MEMORY_SCHEMA = {
    "name": "fetch_episodic_memory",
    "description": (
        "Fetch recent episodic memory items, optionally filtered by query terms. "
        "Use scope='session' (default) for same-session recall, scope='all' for cross-session."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "session_id": {
                "type": "string",
                "description": "Session identifier to scope results to. Required unless scope='all'.",
            },
            "query": {
                "type": "string",
                "description": "Optional keyword search — memories whose content contains any query word are returned first.",
            },
            "scope": {
                "type": "string",
                "enum": ["session", "all"],
                "default": "session",
                "description": "'session' filters by session_id. 'all' searches across all sessions.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 50,
                "default": 5,
            },
        },
        "required": [],
        "additionalProperties": False,
    },
}

CLEANUP_EPISODIC_MEMORY_SCHEMA = {
    "name": "cleanup_episodic_memory",
    "description": (
        "Delete episodic memories by session, age, or source. Returns the count of deleted rows."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "session_id": {
                "type": "string",
                "description": "Delete all memories for this session.",
            },
            "older_than_days": {
                "type": "integer",
                "minimum": 1,
                "description": "Delete memories older than this many days.",
            },
            "source": {
                "type": "string",
                "description": "Delete memories with this source value.",
            },
        },
        "required": [],
        "additionalProperties": False,
    },
}


def store_episodic_memory(args: dict, cursor: sqlite3.Cursor) -> dict:
    session_id = str(args.get("session_id", "")).strip()
    role = str(args.get("role", "any")).strip()
    content = str(args.get("content", "")).strip()
    source = str(args.get("source", "")).strip()
    created_at = args.get("created_at", date.today().isoformat())
    expires_at = args.get("expires_at")

    if not session_id:
        return {"stored": False, "error": "session_id is required"}
    if not content:
        return {"stored": False, "error": "content is required"}
    if len(content) > 10000:
        return {"stored": False, "error": "content exceeds 10000 character limit"}
    if not source:
        return {"stored": False, "error": "source is required"}
    if role not in ("user", "assistant", "system", "any", "buffer_overflow"):
        return {"stored": False, "error": f"invalid role: {role!r}"}

    cursor.execute(
        "INSERT INTO EpisodicMemory (session_id, role, content, source, created_at, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (session_id, role, content, source, created_at, expires_at),
    )
    cursor.connection.commit()
    return {"stored": True, "session_id": session_id}


def fetch_episodic_memory(args: dict, cursor: sqlite3.Cursor) -> dict:
    session_id = args.get("session_id", "")
    query = args.get("query", "")
    scope = args.get("scope", "session")
    limit = args.get("limit", 5)

    where_clauses = ["(expires_at IS NULL OR expires_at > datetime('now'))"]
    params: list = []

    if scope == "session" and session_id:
        where_clauses.append("session_id = ?")
        params.append(session_id)

    if query:
        keywords = [kw.strip().lower() for kw in query.split() if kw.strip()]
        kw_conditions = " OR ".join(["LOWER(content) LIKE ?" for _ in keywords])
        where_clauses.append(f"({kw_conditions})")
        params.extend([f"%{kw}%" for kw in keywords])

    where_sql = " AND ".join(where_clauses)
    params.append(limit)

    cursor.execute(
        "SELECT id, session_id, role, content, source, created_at, expires_at "
        "FROM EpisodicMemory "
        f"WHERE {where_sql} "
        "ORDER BY id DESC LIMIT ?",
        params,
    )

    rows = cursor.fetchall()
    memories = [
        {
            "id": row[0],
            "session_id": row[1],
            "role": row[2],
            "content": row[3],
            "source": row[4],
            "created_at": row[5],
            "expires_at": row[6],
        }
        for row in rows
    ]
    return {"memories": memories, "count": len(memories)}


def cleanup_episodic_memory(args: dict, cursor: sqlite3.Cursor) -> dict:
    session_id = args.get("session_id")
    older_than_days = args.get("older_than_days")
    source = args.get("source")

    if not session_id and not older_than_days and not source:
        return {"deleted_count": 0, "error": "provide at least one filter: session_id, older_than_days, or source"}

    where_clauses = []
    params: list = []

    if session_id:
        where_clauses.append("session_id = ?")
        params.append(session_id)
    if older_than_days:
        where_clauses.append("created_at < datetime('now', ?)")
        params.append(f"-{int(older_than_days)} days")
    if source:
        where_clauses.append("source = ?")
        params.append(source)

    where_sql = " AND ".join(where_clauses)
    cursor.execute(f"DELETE FROM EpisodicMemory WHERE {where_sql}", params)
    deleted = cursor.rowcount
    cursor.connection.commit()
    return {"deleted_count": deleted}


# ----------------------------------------------------------------------
# Semantic memory (ConsolidatedFacts) tools
# ----------------------------------------------------------------------

QUERY_SEMANTIC_MEMORY_SCHEMA = {
    "name": "query_semantic_memory",
    "description": (
        "Query consolidated semantic facts by key or value keyword. "
        "Returns active facts with version and timestamp."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Keyword to search for in fact_key or fact_value.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 50,
                "default": 5,
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
}

STORE_SEMANTIC_MEMORY_SCHEMA = {
    "name": "store_semantic_memory",
    "description": (
        "Store or update a consolidated semantic fact. "
        "If the key exists, the version is incremented and history is recorded."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "key": {
                "type": "string",
                "description": "Fact identifier, e.g. 'chemical:herbicide_x:rei'.",
            },
            "value": {
                "type": "string",
                "description": "The fact value, e.g. 'REI 48h'.",
            },
            "source": {
                "type": "string",
                "description": "Origin of this fact, e.g. 'consolidation', 'manual'.",
            },
        },
        "required": ["key", "value", "source"],
        "additionalProperties": False,
    },
}

RUN_CONSOLIDATION_SCHEMA = {
    "name": "run_consolidation",
    "description": (
        "Run a periodic consolidation pass over episodic memories. "
        "Extracts facts, resolves conflicts, and persists to semantic memory."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "max_age_days": {
                "type": "integer",
                "minimum": 1,
                "default": 90,
                "description": "Only consolidate episodes from the last N days.",
            },
        },
        "required": [],
        "additionalProperties": False,
    },
}


def query_semantic_memory(args: dict, cursor: sqlite3.Cursor) -> dict:
    query = str(args.get("query", "")).strip()
    limit = args.get("limit", 5)

    if not query:
        return {"facts": [], "count": 0, "error": "query is required"}

    keywords = [kw.strip().lower() for kw in query.split() if kw.strip()]
    if not keywords:
        return {"facts": [], "count": 0}

    conditions = " OR ".join(
        ["(LOWER(fact_key) LIKE ? OR LOWER(fact_value) LIKE ?)" for _ in keywords]
    )
    params: list = []
    for kw in keywords:
        params.extend([f"%{kw}%", f"%{kw}%"])
    params.append(limit)

    cursor.execute(
        "SELECT fact_key, fact_value, version, active, last_updated, source "
        "FROM ConsolidatedFacts "
        f"WHERE active = 1 AND ({conditions}) "
        "ORDER BY last_updated DESC LIMIT ?",
        params,
    )

    rows = cursor.fetchall()
    facts = [
        {
            "key": row[0],
            "value": row[1],
            "version": row[2],
            "active": bool(row[3]),
            "last_updated": row[4],
            "source": row[5],
        }
        for row in rows
    ]
    return {"facts": facts, "count": len(facts)}


def store_semantic_memory(args: dict, cursor: sqlite3.Cursor) -> dict:
    from datetime import datetime, timezone

    key = str(args.get("key", "")).strip()
    value = str(args.get("value", "")).strip()
    source = str(args.get("source", "")).strip()

    if not key:
        return {"stored": False, "error": "key is required"}
    if not value:
        return {"stored": False, "error": "value is required"}
    if not source:
        return {"stored": False, "error": "source is required"}

    now_iso = datetime.now(timezone.utc).isoformat()

    cursor.execute(
        "SELECT fact_key, fact_value, version, active, last_updated "
        "FROM ConsolidatedFacts WHERE fact_key = ?",
        (key,),
    )
    existing = cursor.fetchone()

    if existing is None:
        cursor.execute(
            "INSERT INTO ConsolidatedFacts (fact_key, fact_value, version, active, last_updated, source, created_at) "
            "VALUES (?, ?, 1, 1, ?, ?, ?)",
            (key, value, now_iso, source, now_iso),
        )
        cursor.execute(
            "INSERT INTO FactHistory (fact_key, status, value, previous_value, source, resolution, created_at) "
            "VALUES (?, 'created', ?, NULL, ?, 'manual-store', ?)",
            (key, value, source, now_iso),
        )
        cursor.connection.commit()
        return {"stored": True, "key": key, "version": 1}

    prev_value = existing[1]
    prev_version = existing[2]

    if prev_value == value:
        return {"stored": True, "key": key, "version": prev_version, "unchanged": True}

    new_version = prev_version + 1
    cursor.execute(
        "UPDATE ConsolidatedFacts SET fact_value = ?, version = ?, last_updated = ?, source = ? "
        "WHERE fact_key = ?",
        (value, new_version, now_iso, source, key),
    )
    cursor.execute(
        "INSERT INTO FactHistory (fact_key, status, value, previous_value, source, resolution, created_at) "
        "VALUES (?, 'superseded', ?, ?, ?, 'manual-update', ?)",
        (key, value, prev_value, source, now_iso),
    )
    cursor.connection.commit()
    return {"stored": True, "key": key, "version": new_version}


def run_consolidation(args: dict, cursor: sqlite3.Cursor) -> dict:
    from memory.consolidation import run_periodic_consolidation

    max_age_days = args.get("max_age_days", 90)
    result = run_periodic_consolidation(cursor.connection, max_age_days=max_age_days)
    return result


def check_field_status(args: dict, cursor: sqlite3.Cursor) -> dict:
    """
    Look up field status by field_id (string format like 'f1').
    Returns field info including crop, crop stage, and last treatment.
    """
    field_id_str = args["field_id"]
    
    # Convert string ID (e.g., "f1") to integer (1)
    try:
        field_id = int(field_id_str[1:]) if field_id_str.startswith('f') else int(field_id_str)
    except (ValueError, IndexError):
        raise ValueError(f"Invalid field_id format: {field_id_str}")
    
    cursor.execute(
        """SELECT f.field_id, f.site_name, c.crop_name, c.growth_stage,
                  f.last_treatment_date, f.last_treatment_chemical_id
           FROM Fields f
           LEFT JOIN Crops c ON f.crop_id = c.crop_id
           WHERE f.field_id = ?""",
        (field_id,),
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"No such field: {field_id_str}")
    return {
        "field_id": f"f{row[0]}",
        "site_name": row[1],
        "crop": row[2],
        "crop_stage": row[3],
        "last_treatment_date": row[4],
        "last_treatment_chemical_id": row[5],
    }


def get_inventory(args: dict, cursor: sqlite3.Cursor) -> dict:
    """
    Look up inventory quantities for chemicals.
    Accepts optional chemical_id in format 'chem1'.
    """
    chemical_id_str = args.get("chemical_id")
    
    if chemical_id_str:
        # Convert string ID (e.g., "chem2") to integer (2)
        try:
            chemical_id = int(chemical_id_str.replace('chem', '')) if 'chem' in chemical_id_str else int(chemical_id_str)
        except ValueError:
            raise ValueError(f"Invalid chemical_id format: {chemical_id_str}")
        
        cursor.execute(
            "SELECT chemical_id, quantity_on_hand, unit FROM Inventory WHERE chemical_id = ?",
            (chemical_id,),
        )
        rows = cursor.fetchall()
    else:
        cursor.execute("SELECT chemical_id, quantity_on_hand, unit FROM Inventory")
        rows = cursor.fetchall()

    return {
        "inventory": [
            {"chemical_id": f"chem{r[0]}", "quantity_on_hand": r[1], "unit": r[2]} for r in rows
        ]
    }


def request_pesticide_application(args: dict, cursor: sqlite3.Cursor, worker_session_role: str) -> dict:
    """
    Request a pesticide application. Defensive write-tool: only certified applicators
    can make this request. Creates a Chemical_Applications record with Pending status.
    """
    # Verify worker has certified_applicator role
    if worker_session_role != "certified_applicator":
        raise ValueError(f"Only certified applicators can request pesticide applications. Current role: {worker_session_role}")
    
    field_id_str = args.get("field_id")
    chemical_id_str = args.get("chemical_id")
    worker_id_str = args.get("worker_id")
    
    if not all([field_id_str, chemical_id_str, worker_id_str]):
        raise ValueError("field_id, chemical_id, and worker_id are required")
    
    # Parse IDs
    try:
        field_id = int(field_id_str[1:]) if field_id_str.startswith('f') else int(field_id_str)
        chemical_id = int(chemical_id_str.replace('chem', '')) if 'chem' in chemical_id_str else int(chemical_id_str)
        worker_id = int(worker_id_str[1:]) if worker_id_str.startswith('w') else int(worker_id_str)
    except (ValueError, IndexError):
        raise ValueError(f"Invalid ID format(s): field_id={field_id_str}, chemical_id={chemical_id_str}, worker_id={worker_id_str}")
    
    # Verify field exists
    cursor.execute("SELECT field_id FROM Fields WHERE field_id = ?", (field_id,))
    if cursor.fetchone() is None:
        raise ValueError(f"No such field: {field_id_str}")
    
    # Verify chemical exists
    cursor.execute("SELECT chemical_id, is_restricted FROM Chemicals WHERE chemical_id = ?", (chemical_id,))
    chem_row = cursor.fetchone()
    if chem_row is None:
        raise ValueError(f"No such chemical: {chemical_id_str}")
    
    is_restricted = chem_row[1]
    
    # Verify worker exists and is certified
    cursor.execute("SELECT worker_id, is_certified FROM Workers WHERE worker_id = ?", (worker_id,))
    worker_row = cursor.fetchone()
    if worker_row is None:
        raise ValueError(f"No such worker: {worker_id_str}")
    if not worker_row[1]:
        raise ValueError(f"Worker {worker_id_str} is not certified to apply chemicals")
    
    # Create application record with Pending status
    from datetime import date
    today = str(date.today())
    
    cursor.execute(
        """INSERT INTO Chemical_Applications 
           (field_id, chemical_id, requested_by, status, request_date)
           VALUES (?, ?, ?, ?, ?)""",
        (field_id, chemical_id, worker_id, "Pending", today)
    )
    cursor.connection.commit()
    
    application_id = cursor.lastrowid
    
    return {
        "application_id": application_id,
        "field_id": field_id_str,
        "chemical_id": chemical_id_str,
        "worker_id": worker_id_str,
        "status": "Pending",
        "request_date": today,
        "is_restricted": bool(is_restricted),
        "message": f"Application {application_id} created with Pending status. Awaiting approval from certified approver."
    }


def update_inventory(args: dict, cursor: sqlite3.Cursor, worker_session_role: str) -> dict:
    """
    Update inventory quantity for a chemical. Defensive write-tool: only
    certified applicators can update inventory. Applies a signed delta to
    Inventory.quantity_on_hand and refuses to drive stock negative.
    """
    if worker_session_role != "certified_applicator":
        raise ValueError(f"Only certified applicators can update inventory. Current role: {worker_session_role}")

    chemical_id_str = args.get("chemical_id")
    quantity_delta = args.get("quantity_delta")
    worker_id_str = args.get("worker_id")
    reason = args.get("reason", "")

    if not all([chemical_id_str, quantity_delta is not None, worker_id_str]):
        raise ValueError("chemical_id, quantity_delta, and worker_id are required")
    if not isinstance(quantity_delta, int) or isinstance(quantity_delta, bool):
        raise ValueError(f"quantity_delta must be an integer, got: {quantity_delta!r}")
    if quantity_delta == 0:
        raise ValueError("quantity_delta must be non-zero")

    try:
        chemical_id = int(chemical_id_str.replace('chem', '')) if 'chem' in chemical_id_str else int(chemical_id_str)
        worker_id = int(worker_id_str[1:]) if worker_id_str.startswith('w') else int(worker_id_str)
    except (ValueError, IndexError):
        raise ValueError(f"Invalid ID format(s): chemical_id={chemical_id_str}, worker_id={worker_id_str}")

    cursor.execute("SELECT chemical_id FROM Chemicals WHERE chemical_id = ?", (chemical_id,))
    if cursor.fetchone() is None:
        raise ValueError(f"No such chemical: {chemical_id_str}")

    cursor.execute("SELECT worker_id, is_certified FROM Workers WHERE worker_id = ?", (worker_id,))
    worker_row = cursor.fetchone()
    if worker_row is None:
        raise ValueError(f"No such worker: {worker_id_str}")
    if not worker_row[1]:
        raise ValueError(f"Worker {worker_id_str} is not certified to update inventory")

    cursor.execute(
        "SELECT quantity_on_hand, unit FROM Inventory WHERE chemical_id = ?",
        (chemical_id,),
    )
    inv_row = cursor.fetchone()
    if inv_row is None:
        raise ValueError(f"No inventory record for: {chemical_id_str}")

    old_quantity, unit = inv_row
    new_quantity = old_quantity + quantity_delta
    if new_quantity < 0:
        raise ValueError(
            f"Update would drive inventory negative for {chemical_id_str}: "
            f"{old_quantity} + ({quantity_delta}) < 0"
        )

    cursor.execute(
        "UPDATE Inventory SET quantity_on_hand = ? WHERE chemical_id = ?",
        (new_quantity, chemical_id),
    )
    cursor.connection.commit()

    return {
        "updated": True,
        "chemical_id": f"chem{chemical_id}",
        "worker_id": worker_id_str,
        "previous_quantity": old_quantity,
        "quantity_delta": quantity_delta,
        "new_quantity": new_quantity,
        "unit": unit,
        "reason": reason,
        "message": (
            f"Inventory for chem{chemical_id} updated from {old_quantity} to "
            f"{new_quantity} {unit} by worker {worker_id_str}."
        ),
    }
