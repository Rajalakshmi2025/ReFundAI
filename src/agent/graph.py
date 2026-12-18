"""LangGraph 'Gatekeeper / Policy-Routing' workflow.

    extract -> lookup -> verify -> (auto_approve | human_escalate) -> respond

- extract : find the order id (regex) + summarise the reason (LLM)
- lookup  : official SQLite MCP server -> read the order row
- verify  : our FastMCP tool -> deterministic policy check (NO LLM)
- route   : plain Python picks auto_approve or human_escalate
- respond : LLM writes the customer reply (decision is already fixed)
5 steps in total, so recursion_limit=6 is enough and loops are impossible.
"""
import ast
import re
from typing import Optional, TypedDict

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import END, START, StateGraph

from src.config import RECURSION_LIMIT, get_langfuse_handler, mcp_servers
from src.prompts import EXTRACT_REASON_PROMPT, REPLY_PROMPT

ORDER_ID_RE = re.compile(r"\bORD-\d{4}\b", re.IGNORECASE)
WANTED_TOOLS = {"read_query", "verify_return_policy", "log_ticket_decision"}  # 3 tools (<= 4)


class State(TypedDict, total=False):
    message: str
    order_id: Optional[str]
    reason_text: str
    order: Optional[dict]
    verdict: dict
    decision: str
    ticket_id: Optional[int]
    reply: str


def _text(result) -> str:
    """MCP tool results can be a string, a list of content blocks, or a dict-like. Normalise."""
    if isinstance(result, str):
        return result
    if isinstance(result, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in result)
    return str(result)


def _as_dict(result) -> dict:
    if isinstance(result, dict):
        return result
    text = _text(result).strip()
    try:
        return ast.literal_eval(text)
    except Exception:
        import json
        return json.loads(text)


async def load_tools() -> dict:
    client = MultiServerMCPClient(mcp_servers())
    tools = await client.get_tools()
    return {t.name: t for t in tools if t.name in WANTED_TOOLS}


def build_graph(tools: dict, llm=None):
    """llm=None -> no-LLM mode (templates). Used for fast offline tests."""

    async def extract(state: State, config) -> State:
        m = ORDER_ID_RE.search(state["message"])
        order_id = m.group(0).upper() if m else None
        reason = state["message"]
        if llm is not None:
            try:
                out = await llm.ainvoke(EXTRACT_REASON_PROMPT.format(message=state["message"]), config=config)
                reason = out.content.strip() or reason
            except Exception:
                pass
        return {"order_id": order_id, "reason_text": reason}

    async def lookup(state: State, config) -> State:
        if not state.get("order_id"):
            return {"order": None}
        # order_id already matched ^ORD-\d{4}$ by regex, so this SQL is safe
        sql = ("SELECT order_id, category, amount_inr, delivered_date, status "
               f"FROM orders WHERE order_id = '{state['order_id']}'")
        raw = await tools["read_query"].ainvoke({"query": sql}, config=config)
        rows = ast.literal_eval(_text(raw).strip() or "[]")
        return {"order": rows[0] if rows else None}

    async def verify(state: State, config) -> State:
        o = state.get("order")
        if not state.get("order_id"):
            return {"verdict": {"eligible": False, "reason": "No order id found in the message."}}
        if not o:
            return {"verdict": {"eligible": False, "reason": f"Order {state['order_id']} not found."}}
        res = await tools["verify_return_policy"].ainvoke(
            {"category": o["category"], "amount_inr": o["amount_inr"],
             "delivered_date": o["delivered_date"], "status": o["status"]}, config=config)
        return {"verdict": _as_dict(res)}

    def route(state: State) -> str:
        return "auto_approve" if state["verdict"].get("eligible") else "human_escalate"

    async def _log(state: State, config, decision: str) -> State:
        res = await tools["log_ticket_decision"].ainvoke(
            {"order_id": state.get("order_id") or "UNKNOWN", "decision": decision,
             "reason": state["verdict"]["reason"]}, config=config)
        return {"decision": decision, "ticket_id": _as_dict(res).get("ticket_id")}

    async def auto_approve(state: State, config) -> State:
        return await _log(state, config, "approved")

    async def human_escalate(state: State, config) -> State:
        return await _log(state, config, "escalated")

    async def respond(state: State, config) -> State:
        decision, reason = state["decision"], state["verdict"]["reason"]
        fallback = (f"Your refund for {state.get('order_id')} is approved. {reason}" if decision == "approved"
                    else f"Your request for {state.get('order_id') or 'your order'} has been sent to a human agent "
                         f"for review. {reason}")
        if llm is None:
            return {"reply": fallback}
        try:
            out = await llm.ainvoke(REPLY_PROMPT.format(order_id=state.get("order_id"), decision=decision,
                                                       reason=reason), config=config)
            return {"reply": out.content.strip() or fallback}
        except Exception:
            return {"reply": fallback}

    g = StateGraph(State)
    for name, fn in [("extract", extract), ("lookup", lookup), ("verify", verify),
                     ("auto_approve", auto_approve), ("human_escalate", human_escalate), ("respond", respond)]:
        g.add_node(name, fn)
    g.add_edge(START, "extract")
    g.add_edge("extract", "lookup")
    g.add_edge("lookup", "verify")
    g.add_conditional_edges("verify", route, {"auto_approve": "auto_approve", "human_escalate": "human_escalate"})
    g.add_edge("auto_approve", "respond")
    g.add_edge("human_escalate", "respond")
    g.add_edge("respond", END)
    return g.compile()


async def run_request(graph, message: str, session_id: str, use_langfuse: bool = True) -> dict:
    """Runs one customer message through the graph with Langfuse tracing. Returns final state."""
    callbacks, handler = [], None
    if use_langfuse:
        handler = get_langfuse_handler()
        if handler:
            callbacks = [handler]
    config = {"callbacks": callbacks, "recursion_limit": RECURSION_LIMIT,
              "run_name": "refund-request",
              "metadata": {"langfuse_session_id": session_id, "langfuse_tags": ["refund-agent", "gatekeeper"]}}
    state = await graph.ainvoke({"message": message}, config=config)
    if handler:
        try:
            from langfuse import get_client
            lf = get_client()
            trace_id = getattr(handler, "last_trace_id", None)
            state["trace_id"] = trace_id
            if trace_id:
                # tag-like score so you can filter approved vs escalated in the Langfuse UI
                lf.create_score(trace_id=trace_id, name="decision", value=state["decision"],
                                data_type="CATEGORICAL")
            lf.flush()
        except Exception as e:  # tracing must never break the app
            print(f"[langfuse warning] {e}")
    return state
