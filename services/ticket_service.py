import sqlite3, datetime, json
from services.db import get_conn

def list_tickets(status="open"):
    conn = get_conn(); conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if status == "all":
        cur.execute("SELECT * FROM Tickets ORDER BY created_at DESC")
    else:
        cur.execute("SELECT * FROM Tickets WHERE status=? ORDER BY created_at DESC", (status,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_ticket(tid: int):
    conn = get_conn(); conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM Tickets WHERE ticket_id=?", (tid,))
    row = cur.fetchone(); conn.close()
    return dict(row) if row else None

def create_ticket(graph_id: str, run_id: str, title: str, description: str, priority="normal") -> int:
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    cur.execute("INSERT INTO Tickets (graph_id, run_id, status, priority, title, description, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?)",
                (graph_id, run_id, "open", priority, title, description, now, now))
    tid = cur.lastrowid
    conn.commit(); conn.close()
    return tid

def update_ticket_status(tid: int, status: str):
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    cur.execute("UPDATE Tickets SET status=?, updated_at=?, resolved_at=? WHERE ticket_id=?", (status, now, now if status=="resolved" else None, tid))
    conn.commit(); conn.close()

def retry_ticket(tid: int):
    t = get_ticket(tid)
    if not t: raise ValueError("Ticket not found")
    # resume via hitl_service generic
    from services.hitl_service import sync_resume
    return sync_resume(t["graph_id"], t["run_id"], "approve", f"retry ticket {tid}")
