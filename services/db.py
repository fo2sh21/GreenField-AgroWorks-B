import os, sqlite3
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("GREENFIELD_DB_PATH") or os.path.join(PROJECT_ROOT, "greenfield.db")
CHECKPOINT_DB = os.environ.get("GREENFIELD_CHECKPOINT_DB") or os.path.join(PROJECT_ROOT, "db", "checkpoints.db")

def get_conn(path=DB_PATH):
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def ensure_migrations():
    conn = get_conn()
    cur = conn.cursor()
    for sql in [
        """CREATE TABLE IF NOT EXISTS ToolRegistry (
            tool_name TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 1,
            roles TEXT NOT NULL DEFAULT '["field_hand","certified_applicator"]',
            description TEXT, updated_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS RAGDocuments (
            doc_id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL UNIQUE,
            filename TEXT NOT NULL, chunk_count INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS Tickets (
            ticket_id INTEGER PRIMARY KEY, graph_id TEXT NOT NULL, run_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open', priority TEXT NOT NULL DEFAULT 'normal',
            title TEXT NOT NULL, description TEXT NOT NULL, assigned_to TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, resolved_at TEXT)""",
        """CREATE TABLE IF NOT EXISTS HITLTasks (
            task_id INTEGER PRIMARY KEY, graph_id TEXT NOT NULL, run_id TEXT NOT NULL,
            checkpoint_id TEXT, node_name TEXT NOT NULL, task_type TEXT NOT NULL,
            payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            decision TEXT, decision_note TEXT, field_decisions TEXT, created_at TEXT NOT NULL, completed_at TEXT)""",
        """CREATE TABLE IF NOT EXISTS Conversations (
            message_id INTEGER PRIMARY KEY, run_id TEXT NOT NULL, graph_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL)""",
    ]:
        try: cur.execute(sql)
        except Exception: pass
    conn.commit(); conn.close()

def db_path(): return DB_PATH
def checkpoint_path(): return CHECKPOINT_DB
