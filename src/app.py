"""Command-line demo.  Usage:  python -m src.app          (interactive)
                              python -m src.app "Refund ORD-1001, size is wrong"
"""
import asyncio
import sys

from src.agent.graph import build_graph, load_tools, run_request
from src.config import get_llm, langfuse_enabled, new_session_id


async def main():
    tools = await load_tools()
    graph = build_graph(tools, get_llm())
    session_id = new_session_id()
    print(f"Refund desk ready. Session: {session_id} | Langfuse: {'ON' if langfuse_enabled() else 'OFF (no keys)'}")
    one_shot = " ".join(sys.argv[1:]).strip()
    while True:
        msg = one_shot or input("\nCustomer> ").strip()
        if msg.lower() in {"exit", "quit", ""}:
            break
        s = await run_request(graph, msg, session_id)
        print(f"\n[order={s.get('order_id')}] decision = {s['decision'].upper()}  (ticket #{s.get('ticket_id')})")
        print(f"[policy] {s['verdict']['reason']}")
        print(f"[reply ] {s['reply']}")
        if one_shot:
            break


if __name__ == "__main__":
    asyncio.run(main())
