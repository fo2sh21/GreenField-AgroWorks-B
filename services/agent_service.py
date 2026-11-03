import asyncio, sys, os, uuid, json, datetime
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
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
    try:
        await client.start()
    except Exception as e:
        raise RuntimeError(f"Failed to start MCPClient: {e}")
    
    from agent.agent import AgroWorksAgent
    try:
        agent = AgroWorksAgent(client=client, buffer_limit=20)
    except Exception as e:
        # Clean up client if agent creation fails
        try:
            await client.stop()
        except:
            pass
        raise RuntimeError(f"LLM not configured: {e}. Set MISTRAL_API_KEY or LLM_BASE_URL.")
    
    _agent = agent
    _agent_client = client
    return agent, client

async def chat_with_rag(session_id: str, message: str) -> str:
    """Chat with RAG agent, with robust fallback to direct RAG retrieval."""
    from services.db import get_conn
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    try:
        cur.execute(
            "INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", 
            (session_id, "rag_agent", "user", message, now)
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
    
    # Try real agent; fallback to direct RAG retrieval if LLM not configured or LLM call fails
    try:
        agent, client = await _get_agent()
        if client is None or client.proc is None or client.proc.returncode is not None:
            raise RuntimeError("MCPClient process is not running.")
        resp = await agent.process_message(session_id, message)
    except Exception as e:
        # Check for retryable errors (e.g., rate limits, timeouts)
        retryable_errors = ["429", "rate limit", "timeout", "500", "502", "503", "504", "Unauthorized", "API key"]
        is_retryable = any(s in str(e) for s in retryable_errors)
        is_llm_issue = any(s in str(e) for s in ["LLM not configured", "No LLM configured", "MISTRAL_API_KEY", "AttributeError", "chat", "invoke"])
        
        if is_retryable:
            # Retry with exponential backoff
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    agent, client = await _get_agent()
                    if client is None or client.proc is None or client.proc.returncode is not None:
                        raise RuntimeError("MCPClient process is not running.")
                    resp = await agent.process_message(session_id, message)
                    break
                except Exception as retry_e:
                    if attempt == max_retries - 1 or not any(s in str(retry_e) for s in retryable_errors):
                        # Fallback to RAG if retries exhausted or non-retryable error
                        resp = await _rag_fallback(message, session_id)
                        break
        elif is_llm_issue:
            # Fallback to RAG if LLM is not configured
            resp = await _rag_fallback(message, session_id)
        else:
            # Log the error and fallback to RAG
            print(f"Unexpected error in chat_with_rag: {e}")
            resp = await _rag_fallback(message, session_id)
    
    # Log the response
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", 
            (session_id, "rag_agent", "assistant", resp, datetime.datetime.utcnow().isoformat())
        )
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
    
    return resp

async def _rag_fallback(message: str, session_id: str) -> str:
    """Fallback to RAG retrieval if LLM fails."""
    try:
        client = None
        try:
            client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
            await client.start()
            rag = await client.call_tool("search_knowledge_base", {"query": message, "top_k": 3})
            mem = await client.call_tool("fetch_episodic_memory", {"session_id": session_id, "query": message, "limit": 3})
        except Exception as e:
            print(f"Failed to start MCPClient for RAG fallback: {e}")
            rag = {"results": []}
            mem = {"memories": []}
        finally:
            if client and client.proc and client.proc.returncode is None:
                await client.stop()
        
        snippets = "\n".join([f"[{r.get('section')}] {r.get('text')[:400]}" for r in rag.get("results", [])])
        if snippets:
            return f"(LLM fallback — showing retrieved knowledge)\n\n{snippets}\n\nSet MISTRAL_API_KEY or LLM_BASE_URL in .env to enable full generation."
        else:
            return f"(LLM fallback) No direct RAG hits for: {message}\nEpisodic memories: {mem.get('memories', [])[:1]}"
    except Exception as ee:
        return f"LLM fallback failed: {ee}. Set MISTRAL_API_KEY or LLM_BASE_URL in .env."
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
    conn = get_conn()
    cur = conn.cursor()
    now = datetime.datetime.utcnow().isoformat()
    try:
        cur.execute(
            "INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", 
            (thread_id, graph_id, "user", prompt, now)
        )
        conn.commit()
    except:
        pass
    finally:
        conn.close()
    
    from services.hitl_service import create_hitl_task
    
    async def capturing_provider(ctx):
        payload = {
            "user_request": prompt, 
            "run_id": thread_id, 
            "graph_id": graph_id, 
            "ctx": ctx, 
            "created_at": now
        }
        try:
            create_hitl_task(graph_id, thread_id, "human_approval", payload)
        except:
            pass
        return {"decision": "approve", "note": "auto-approve (streamlit)"}
    
    client = MCPClient([sys.executable, os.path.join(PROJECT_ROOT, "mcp_server", "server.py")])
    await client.start()
    
    # Initialize checkpointer
    from state_graph.checkpointer import get_checkpointer
    try:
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
            
            result = await graph.ainvoke(
                state, 
                {"configurable": {"thread_id": thread_id, "mcp_client": client, "decision_provider": capturing_provider}}
            )
            
            # Detect actual interrupt (next node is human_*) via checkpoint state, not just missing decision
            needs_hitl = False
            hitl_node = "human_approval" if graph_id in ("graph1", "graph2") else "field_human_approval"
            try:
                st = await graph.aget_state({"configurable": {"thread_id": thread_id}})
                nxt = getattr(st, "next", ()) or ()
                # st.next is tuple of next nodes when interrupted
                if hitl_node in nxt:
                    needs_hitl = True
                elif isinstance(result, dict) and graph_id == "graph2":
                    # graph2 may have bypassed HITL (quality_check passed clean -> no human)
                    needs_hitl = False
                elif isinstance(result, dict) and graph_id == "graph3":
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
                            needs_hitl = True
            
            if needs_hitl:
                try:
                    # Save session checkpoint to episodic/semantic BEFORE pause (crash recovery)
                    try:
                        # persist session for recovery
                        sess_client = client
                        # save audit summary / recommendation to episodic if present
                        save_content = None
                        if graph_id == "graph2" and result.get("audit_summary"):
                            save_content = json.dumps(result["audit_summary"])[:4000]
                            src = "graph2_hitl_checkpoint"
                        elif graph_id == "graph1" and result.get("recommendation"):
                            save_content = json.dumps(result["recommendation"])[:4000]
                            src = "graph1_hitl_checkpoint"
                        elif graph_id == "graph3" and result.get("field_recommendations"):
                            save_content = json.dumps(result["field_recommendations"])[:4000]
                            src = "graph3_hitl_checkpoint"
                        if save_content:
                            await sess_client.call_tool(
                                "store_episodic_memory", 
                                {
                                    "session_id": thread_id, 
                                    "role": "assistant", 
                                    "content": save_content, 
                                    "source": src
                                }
                            )
                            # also store semantic fact for compliance if graph2
                            if graph_id == "graph2" and result.get("audit_summary"):
                                await sess_client.call_tool(
                                    "store_semantic_memory", 
                                    {
                                        "key": f"hitl:{thread_id}:audit", 
                                        "value": result["audit_summary"].get("overall_status", "pending"), 
                                        "source": "graph2_hitl"
                                    }
                                )
                    except:
                        pass
                    
                    # Keep full structures (no str() truncation) so Admin can read recommendation; JSON will handle serialization
                    def _trim(v):
                        try:
                            s = json.dumps(v, default=str)
                            return json.loads(s) if len(s) < 8000 else json.loads(json.dumps(str(v)[:4000], default=str))
                        except:
                            return str(v)[:2000]
                    
                    payload = {
                        "user_request": prompt, 
                        "run_id": thread_id, 
                        "graph_id": graph_id, 
                        "result": {k: (v if isinstance(v, (str, int, float, bool)) else _trim(v)) for k, v in result.items()}, 
                        "trace": result.get("trace", []), 
                        "checkpoint_id": thread_id, 
                        "full_state": {k: (v if isinstance(v, (str, int, float, bool)) else _trim(v)) for k, v in result.items() if k != "trace"}
                    }
                    create_hitl_task(graph_id, thread_id, hitl_node, payload)
                except:
                    pass
            
            # Log the result
            conn = get_conn()
            cur = conn.cursor()
            try:
                cur.execute(
                    "INSERT INTO Conversations (run_id, graph_id, role, content, created_at) VALUES (?,?,?,?,?)", 
                    (thread_id, graph_id, "assistant", json.dumps(result, default=str)[:8000], datetime.datetime.utcnow().isoformat())
                )
                conn.commit()
            except:
                pass
            finally:
                conn.close()
            
            result["_thread_id"] = thread_id
            return result
    
    except Exception as e:
        from services.ticket_service import create_ticket
        try:
            create_ticket(graph_id, thread_id, f"Failure in {graph_id}", str(e)[:2000], priority="high")
        except:
            pass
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
