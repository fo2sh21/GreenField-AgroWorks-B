import json, sqlite3, datetime, os, asyncio, sys
from services.db import get_conn, CHECKPOINT_DB
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)

def list_tasks(status="pending"):
    conn = get_conn(); conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if status == "all":
        cur.execute("SELECT * FROM HITLTasks ORDER BY created_at DESC")
    else:
        cur.execute("SELECT * FROM HITLTasks WHERE status=? ORDER BY created_at DESC", (status,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    # try to JSON-decode payload
    for r in rows:
        try: r["payload_decoded"] = json.loads(r["payload"])
        except: r["payload_decoded"] = {"raw": r["payload"]}
    return rows

def get_task(task_id: int):
    conn = get_conn(); conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM HITLTasks WHERE task_id=?", (task_id,))
    row = cur.fetchone()
    conn.close()
    if not row: return None
    d = dict(row)
    try: d["payload_decoded"] = json.loads(d["payload"])
    except: d["payload_decoded"] = {"raw": d["payload"]}
    return d

def create_hitl_task(graph_id: str, run_id: str, node_name: str, payload: dict) -> int:
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    cur.execute("INSERT INTO HITLTasks (graph_id, run_id, checkpoint_id, node_name, task_type, payload, status, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (graph_id, run_id, payload.get("checkpoint_id"), node_name, "human_approval", json.dumps(payload, default=str), "pending", now))
    tid = cur.lastrowid
    conn.commit(); conn.close()
    return tid

def complete_task(task_id: int, decision: str, note: str = ""):
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    cur.execute("UPDATE HITLTasks SET status='completed', decision=?, decision_note=?, completed_at=? WHERE task_id=?", (decision, note, now, task_id))
    conn.commit(); conn.close()

def get_checkpoint_state(run_id: str):
    # read from checkpoints.db via langgraph sqlite saver
    db_path = CHECKPOINT_DB
    if not os.path.exists(db_path):
        return None
    try:
        import sqlite3
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        # checkpoint table varies by version; try to fetch
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        # langgraph checkpoint tables: checkpoints, checkpoint_writes, checkpoint_blobs
        info = {"tables": tables}
        # try generic fetch of checkpoints for thread_id
        if "checkpoints" in tables:
            cur.execute("SELECT thread_id, checkpoint_id, parent_checkpoint_id, type, checkpoint FROM checkpoints WHERE thread_id=? ORDER BY rowid DESC LIMIT 10", (run_id,))
            rows = cur.fetchall()
            info["checkpoints"] = [{"thread_id": r[0], "checkpoint_id": r[1], "parent": r[2], "type": r[3]} for r in rows]
            if rows:
                try:
                    import json as _json
                    # checkpoint is often msgpack/ json; try decode
                    raw = rows[0][4]
                    info["latest_raw"] = str(raw)[:4000]
                except: pass
        conn.close()
        return info
    except Exception as e:
        return {"error": str(e)}

# Resume helpers: actually invoke graph with updated state
async def resume_graph(graph_id: str, run_id: str, decision: str, note: str):
    if graph_id == "graph1":
        from state_graph.graph1.graph1_graph import build_graph1
        builder = build_graph1
    elif graph_id == "graph2":
        from state_graph.graph2.audit_graph import build_graph2
        builder = build_graph2
    elif graph_id == "graph3":
        from state_graph.graph3.emergency_graph import build_graph3
        builder = build_graph3
    else:
        raise ValueError(f"Unknown graph {graph_id}")
    from agent.mcp_client import MCPClient
    import sys, os
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        from state_graph.checkpointer import get_checkpointer
        async with get_checkpointer() as saver:
            graph = builder(checkpointer=saver)
            # provider that returns the human decision (used if graph re-enters human node)
            async def _resume_provider(ctx):
                return {"decision": decision, "note": note}
            cfg = {"configurable": {"thread_id": run_id, "mcp_client": client, "decision_provider": _resume_provider}}
            if graph_id == "graph3":
                try:
                    state = await graph.aget_state(cfg)
                    vals = state.values if hasattr(state, "values") else {}
                    pending = vals.get("pending_fields", [1])
                except Exception:
                    pending = [1]
                dec_map = {fid: decision for fid in pending}
                if note:
                    for fid in pending:
                        dec_map[f"note_{fid}"] = note
                try:
                    await graph.aupdate_state(cfg, {"field_decisions": dec_map})
                except Exception:
                    pass
                result = await graph.ainvoke(None, cfg)
            else:
                update = {"human_decision": decision, "decision_note": note}
                try:
                    await graph.aupdate_state(cfg, update)
                except Exception:
                    try: graph.update_state(cfg, update)
                    except: pass
                result = await graph.ainvoke(None, cfg)
        return result
    finally:
        await client.stop()

def sync_resume(graph_id, run_id, decision, note):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(resume_graph(graph_id, run_id, decision, note))
    finally:
        try: loop.close()
        except: pass
