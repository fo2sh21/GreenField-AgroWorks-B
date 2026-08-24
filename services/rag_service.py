import os, json, sqlite3, datetime
from services.db import get_conn
from mcp_server.rag.knowledge_base import index_document, remove_document, list_documents as kb_list, keyword_store, vector_store

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mcp_server", "rag", "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

def list_docs():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT source, filename, chunk_count, created_at FROM RAGDocuments ORDER BY created_at DESC")
    db_rows = [{"source": r[0], "filename": r[1], "chunks": r[2], "created_at": r[3]} for r in cur.fetchall()]
    conn.close()
    # also union with kb store not in DB (handbook)
    kb = kb_list()
    # kb entries already include handbook; prefer DB plus handbook
    return {"db_docs": db_rows, "kb_docs": kb, "count_db": len(db_rows)}

def upload_document(filename: str, content: bytes, via_mcp: bool = True) -> dict:
    text = content.decode("utf-8", errors="ignore") if isinstance(content, (bytes, bytearray)) else str(content)
    if not text.strip():
        raise ValueError("Empty document")
    # Try via MCP server first so the server's in-memory store is updated (real integration)
    if via_mcp:
        try:
            import asyncio, sys as _sys
            from agent.mcp_client import MCPClient
            PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            async def _upload():
                c = MCPClient([_sys.executable, os.path.join(PROJECT_ROOT,"mcp_server","server.py")])
                await c.start()
                try:
                    return await c.call_tool("admin_rag_upload", {"filename": filename, "content": text})
                finally: await c.stop()
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            res = loop.run_until_complete(_upload())
            # also index locally for Streamlit process read-path
            safe = res.get("source") or "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
            try:
                index_document(source_name=safe, text=text, prefix=safe)
            except: pass
            return {"source": safe, "filename": filename, "chunks": res.get("chunks",0), "via": "mcp"}
        except Exception as e:
            # fallback to local
            pass
    # local fallback (also used by tests)
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
    fpath = os.path.join(UPLOAD_DIR, safe)
    with open(fpath, "w", encoding="utf-8") as f: f.write(text)
    source = safe
    chunks = index_document(source_name=source, text=text, prefix=safe)
    now = datetime.datetime.utcnow().isoformat()
    conn = get_conn(); cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO RAGDocuments (source, filename, chunk_count, created_at) VALUES (?,?,?,?)", (source, filename, chunks, now))
    conn.commit(); conn.close()
    return {"source": source, "filename": filename, "chunks": chunks, "saved_to": fpath, "via": "local"}

def delete_document(source: str, via_mcp: bool = True) -> dict:
    if via_mcp:
        try:
            import asyncio, sys as _sys
            from agent.mcp_client import MCPClient
            PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            async def _del():
                c = MCPClient([_sys.executable, os.path.join(PROJECT_ROOT,"mcp_server","server.py")])
                await c.start()
                try:
                    return await c.call_tool("admin_rag_delete", {"source": source})
                finally: await c.stop()
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            res = loop.run_until_complete(_del())
            try: remove_document(source)
            except: pass
            return {"source": source, "kb_removed": res.get("removed",0), "db_deleted": res.get("db_deleted",0), "via":"mcp"}
        except Exception as e:
            pass
    removed = remove_document(source)
    conn = get_conn(); cur = conn.cursor()
    cur.execute("DELETE FROM RAGDocuments WHERE source=?", (source,))
    conn.commit()
    deleted = cur.rowcount
    conn.close()
    fpath = os.path.join(UPLOAD_DIR, source)
    if os.path.exists(fpath):
        try: os.remove(fpath)
        except: pass
    return {"source": source, "kb_removed": removed, "db_deleted": deleted, "via":"local"}

def search(query: str, top_k=3):
    from mcp_server.rag.tool import search_knowledge_base
    return search_knowledge_base({"query": query, "top_k": top_k})
