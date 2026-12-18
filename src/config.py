"""Shared setup: Ollama model (num_ctx=8192) + Langfuse CallbackHandler (session_id, tags)."""
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
# Newer Langfuse SDKs read LANGFUSE_BASE_URL (LANGFUSE_HOST is deprecated) - support both.
if os.getenv("LANGFUSE_HOST") and not os.getenv("LANGFUSE_BASE_URL"):
    os.environ["LANGFUSE_BASE_URL"] = os.environ["LANGFUSE_HOST"]

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DB_PATH = str(ROOT / "data" / "orders.db")
RECURSION_LIMIT = 6  # keeps the 4B model from ever looping forever


def get_llm():
    """Local ~4B model. temperature=0 so results are repeatable."""
    from langchain_ollama import ChatOllama
    return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, num_ctx=8192,
                      temperature=0, reasoning=False)


def langfuse_enabled() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def new_session_id(prefix: str = "refund") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def get_langfuse_handler():
    """Returns a Langfuse CallbackHandler, or None if keys are missing (app still works)."""
    if not langfuse_enabled():
        return None
    from langfuse.langchain import CallbackHandler
    return CallbackHandler()


def mcp_servers() -> dict:
    """The two MCP servers the agent talks to (both start automatically over stdio)."""
    env = {**os.environ, "ORDERS_DB_PATH": DB_PATH}
    return {
        # 1) Official SQLite MCP server (free, public)
        "sqlite": {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-c", "import sys; from mcp_server_sqlite import main; sys.exit(main())",
                     "--db-path", DB_PATH],
        },
        # 2) Our own FastMCP server (2 narrow tools)
        "policy": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(ROOT / "src" / "agent" / "mcp_server.py")],
            "env": env,
        },
    }
