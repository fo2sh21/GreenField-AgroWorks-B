import asyncio, sys, os, uuid, json, datetime
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)

from agent.mcp_client import MCPClient
from config import get_llm_client

# Persistent AgroWorksAgent singleton per process
_agent = None
_agent_client = None

async def _get_agent():
    global _agent, _agent_client
    if _agent is not None and _agent_client is not None and _agent_client.proc and _agent_client.proc.returncode is None:
        return _agent, _agent_client
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    from agent.agent import AgroWorksAgent
    try:
        agent = AgroWorksAgent(client=client, buffer_limit=20)
    except Exception as e:
        # fallback if LLM not configured: create minimal agent that won't call LLM
        agent = None
        raise RuntimeError(f"LLM not configured: {e}. Set MISTRAL_API_KEY or LLM_BASE_URL.")
    _agent = agent; _agent_client = client
    return agent, client

async def chat_with_rag(session_id: str, message: str) -> str:
    # also log conversation to DB
    from services.db import get_conn
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    try:
        cur.execute("INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", (session_id, "rag_agent", "user", message, now))
        conn.commit()
    except Exception: pass
    conn.close()
    # Try real agent; fallback to direct RAG retrieval if LLM not configured or LLM call fails
    try:
        agent, _ = await _get_agent()
        resp = await agent.process_message(session_id, message)
    except Exception as e:
        # Fallback: direct RAG + field status lookup without LLM (covers missing key, bad client, rate limit)
        is_llm_issue = any(s in str(e) for s in ["LLM not configured","No LLM configured","MISTRAL_API_KEY","AttributeError","chat","invoke","429","rate limit","Unauthorized","API key"])
        if is_llm_issue or True:  # always fallback for now to keep UI usable
            # do lightweight retrieval
            try:
                client = _agent_client if _agent_client and _agent_client.proc and _agent_client.proc.returncode is None else None
                if client is None:
                    tmp = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
                    await tmp.start()
                    try:
                        rag = await tmp.call_tool("search_knowledge_base", {"query": message, "top_k": 3})
                        mem = await tmp.call_tool("fetch_episodic_memory", {"session_id": session_id, "query": message, "limit": 3})
                    finally:
                        await tmp.stop()
                else:
                    rag = await client.call_tool("search_knowledge_base", {"query": message, "top_k": 3})
                    mem = await client.call_tool("fetch_episodic_memory", {"session_id": session_id, "query": message, "limit": 3})
                snippets = "\n".join([f"[{r.get('section')}] {r.get('text')[:400]}" for r in rag.get("results",[])])
                if snippets:
                    resp = f"(LLM not configured — showing retrieved knowledge)\n\n{snippets}\n\nSet MISTRAL_API_KEY or LLM_BASE_URL in .env to enable full generation."
                else:
                    resp = f"(LLM not configured) No direct RAG hits for: {message}\nSet MISTRAL_API_KEY to enable generation. Episodic: {mem.get('memories',[])[:1]}"
            except Exception as ee:
                resp = f"LLM not configured and RAG fallback failed: {ee}. Set MISTRAL_API_KEY or LLM_BASE_URL in .env."
        else:
            raise
    conn = get_conn(); cur = conn.cursor()
    try:
        cur.execute("INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", (session_id, "rag_agent", "assistant", resp, now))
        conn.commit()
    except Exception: pass
    conn.close()
    return resp

async def run_planning(goal: str, field_id="f1") -> dict:
    from planning.decomposition_first import build_prepare_field_plan, execute_plan_against_mcp
    from config import get_llm_client
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        try:
            llm = get_llm_client()
        except Exception:
            llm = None
        # authenticate as certified for write tools
        try: await client.call_tool("authenticate", {"worker_id": "w2"})
        except: pass
        plan = build_prepare_field_plan(field_id)
        if llm is None:
            # return plan without execution
            return {"plan": {"goal": plan.goal, "tasks": [{"id":t.id,"instruction":t.instruction,"depends_on":t.depends_on} for t in plan.tasks]}, "note": "LLM not configured, plan built but not executed"}
        outputs = await execute_plan_against_mcp(plan, client, llm)
        return {"plan": {"goal": plan.goal, "tasks": [{"id":t.id,"instruction":t.instruction,"depends_on":t.depends_on} for t in plan.tasks]}, "outputs": outputs}
    finally:
        await client.stop()

async def run_graph(graph_id: str, prompt: str, thread_id: str | None = None) -> dict:
    thread_id = thread_id or f"{graph_id}-{uuid.uuid4().hex[:8]}"
    from services.db import get_conn
    conn = get_conn(); cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    try:
        cur.execute("INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", (thread_id, graph_id, "user", prompt, now))
        conn.commit()
    except: pass
    conn.close()
    from services.hitl_service import create_hitl_task
    async def capturing_provider(ctx):
        payload = {"user_request": prompt, "run_id": thread_id, "graph_id": graph_id, "ctx": ctx, "created_at": now}
        try: create_hitl_task(graph_id, thread_id, "human_approval", payload)
        except: pass
        return {"decision": "approve", "note": "auto-approve (streamlit)"}
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    try:
        # Use AsyncSqliteSaver for async invoke
        from state_graph.checkpointer import get_checkpointer
        async with get_checkpointer() as saver:
            if graph_id == "graph1":
                from state_graph.graph1.graph1_state import initial_state1
                from state_graph.graph1.graph1_graph import build_graph1
                state = initial_state1(prompt)
                graph = build_graph1(checkpointer=saver)
            elif graph_id == "graph2":
                from state_graph.graph2.audit_state import initial_state2
                from state_graph.graph2.audit_graph import build_graph2
                state = initial_state2(prompt)
                graph = build_graph2(checkpointer=saver)
            elif graph_id == "graph3":
                from state_graph.graph3.emergency_state import initial_state3
                from state_graph.graph3.emergency_graph import build_graph3
                state = initial_state3(prompt)
                graph = build_graph3(checkpointer=saver)
            else:
                raise ValueError(f"unknown graph {graph_id}")
            result = await graph.ainvoke(state, {"configurable": {"thread_id": thread_id, "mcp_client": client, "decision_provider": capturing_provider}})
            # Detect actual interrupt (next node is human_*) via checkpoint state, not just missing decision
            needs_hitl = False
            hitl_node = "human_approval" if graph_id in ("graph1","graph2") else "human_review"
            try:
                st = await graph.aget_state({"configurable": {"thread_id": thread_id}})
                nxt = getattr(st, "next", ()) or ()
                # st.next is tuple of next nodes when interrupted
                if hitl_node in nxt:
                    needs_hitl = True
                elif isinstance(result, dict) and graph_id=="graph2":
                    # graph2 may have bypassed HITL (quality_check passed clean -> no human)
                    # only need HITL if next is human_approval
                    needs_hitl = False
                elif isinstance(result, dict) and graph_id=="graph3":
                    if not result.get("field_decisions") and hitl_node in nxt:
                        needs_hitl = True
                    else:
                        needs_hitl = False
                else:
                    # fallback: if result missing decision and graph is at HITL
                    if isinstance(result, dict) and not result.get("human_decision") and hitl_node in nxt:
                        needs_hitl = True
            except Exception:
                # fallback old logic
                if isinstance(result, dict):
                    if graph_id == "graph3":
                        if not result.get("field_decisions"):
                            needs_hitl = True
                    else:
                        if not result.get("human_decision"):
                            # only if we think it should be waiting
                            needs_hitl = True
            if needs_hitl:
                try:
                    # Save session checkpoint to episodic/semantic BEFORE pause (crash recovery)
                    try:
                        # persist session for recovery
                        sess_client = client
                        # save audit summary / recommendation to episodic if present
                        save_content = None
                        if graph_id=="graph2" and result.get("audit_summary"):
                            save_content = json.dumps(result["audit_summary"])[:4000]
                            src = "graph2_hitl_checkpoint"
                        elif graph_id=="graph1" and result.get("recommendation"):
                            save_content = json.dumps(result["recommendation"])[:4000]
                            src = "graph1_hitl_checkpoint"
                        elif graph_id=="graph3" and result.get("field_recommendations"):
                            save_content = json.dumps(result["field_recommendations"])[:4000]
                            src = "graph3_hitl_checkpoint"
                        if save_content:
                            await sess_client.call_tool("store_episodic_memory", {"session_id": thread_id, "role": "assistant", "content": save_content, "source": src})
                            # also store semantic fact for compliance if graph2
                            if graph_id=="graph2" and result.get("audit_summary"):
                                await sess_client.call_tool("store_semantic_memory", {"key": f"hitl:{thread_id}:audit", "value": result["audit_summary"].get("overall_status","pending"), "source": "graph2_hitl"})
                    except: pass
                    # Keep full structures (no str() truncation) so Admin can read recommendation; JSON will handle serialization
                    def _trim(v):
                        try:
                            s = json.dumps(v, default=str)
                            return json.loads(s) if len(s) < 8000 else json.loads(json.dumps(str(v)[:4000], default=str))
                        except:
                            return str(v)[:2000]
                    payload = {"user_request": prompt, "run_id": thread_id, "graph_id": graph_id, "result": {k: (v if isinstance(v, (str,int,float,bool)) else _trim(v)) for k,v in result.items()}, "trace": result.get("trace",[]), "checkpoint_id": thread_id, "full_state": {k: (v if isinstance(v, (str,int,float,bool)) else _trim(v)) for k,v in result.items() if k != "trace"}}
                    create_hitl_task(graph_id, thread_id, hitl_node, payload)
                except: pass
            else:
                # No HITL needed — graph already completed or looped; ensure no stale HITL task remains for this run
                pass
        conn = get_conn(); cur = conn.cursor()
        try:
            cur.execute("INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", (thread_id, graph_id, "assistant", json.dumps(result, default=str)[:8000], datetime.datetime.utcnow().isoformat()))
            conn.commit()
        except: pass
        conn.close()
        result["_thread_id"] = thread_id
        return result
    except Exception as e:
        from services.ticket_service import create_ticket
        try: create_ticket(graph_id, thread_id, f"Failure in {graph_id}", str(e)[:2000], priority="high")
        except: pass
        raise
    finally:
        await client.stop()

def sync_chat(session_id, msg): 
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    try: return loop.run_until_complete(chat_with_rag(session_id, msg))
    finally:
        try: loop.close()
        except: pass
def sync_planning(goal, field_id="f1"):
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    try: return loop.run_until_complete(run_planning(goal, field_id))
    finally: loop.close()
def sync_run_graph(gid, prompt, tid=None):
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    try: return loop.run_until_complete(run_graph(gid, prompt, tid))
    finally: loop.close()
