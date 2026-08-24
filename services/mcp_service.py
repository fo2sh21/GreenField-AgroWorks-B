import asyncio, json, sys, os
import streamlit as st
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path: sys.path.insert(0, PROJECT_ROOT)

from agent.mcp_client import MCPClient

SERVER_PATH = os.path.join(PROJECT_ROOT, "mcp_server", "server.py")

@st.cache_resource(show_spinner=False)
def get_mcp_client():
    client = MCPClient([sys.executable, SERVER_PATH])
    # start lazily on first use
    return client

async def ensure_started(client: MCPClient):
    if client.proc is None or client.proc.returncode is not None:
        await client.start()
    return client

async def list_tools(role: str | None = None):
    client = get_mcp_client()
    await ensure_started(client)
    # if role specified, we could authenticate first, but just return current list
    return client.tools

async def call_tool(name: str, args: dict, progress_token=None, on_progress=None):
    client = get_mcp_client()
    await ensure_started(client)
    return await client.call_tool(name, args, progress_token=progress_token, on_progress=on_progress)

async def authenticate(worker_id: str):
    return await call_tool("authenticate", {"worker_id": worker_id})

# Sync wrappers for Streamlit (which runs sync)
def sync_list_tools():
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(list_tools())
    except Exception as e:
        return {"error": str(e)}
    finally:
        try: loop.close()
        except: pass

def sync_call_tool(name, args):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        client = get_mcp_client()
        loop.run_until_complete(ensure_started(client))
        return loop.run_until_complete(client.call_tool(name, args))
    finally:
        try: loop.close()
        except: pass
