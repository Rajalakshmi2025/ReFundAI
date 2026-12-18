
"""LangGraph Gatekeeper / Policy-Routing workflow.

extract -> lookup -> verify -> (auto_approve | human_escalate) -> respond
"""

import ast
import re
from typing import Optional, TypedDict

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.graph import END, START, StateGraph

from src.config import RECURSION_LIMIT, get_langfuse_handler, mcp_servers


# Accept ORD-1001, ORD1001, and ORD 1001.
ORDER_ID_RE = re.compile(r"\bORD[-\s]?(\d{4})\b", re.IGNORECASE)

WANTED_TOOLS = {
    "read_query",
    "verify_return_policy",
    "log_ticket_decision"
}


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
    if isinstance(result, str):
        return result

    if isinstance(result, list):
        return "".join(
            b.get("text", "") if isinstance(b, dict) else str(b)
            for b in result
        )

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

    return {
        tool.name: tool
        for tool in tools
        if tool.name in WANTED_TOOLS
    }


def build_graph(tools: dict, llm=None):

    async def extract(state: State, config) -> State:
        match = ORDER_ID_RE.search(state["message"])

        # Normalise the extracted ID to ORD-1234.
        order_id = f"ORD-{match.group(1)}" if match else None

        reason = state["message"]

        if llm is not None:
            try:
                prompt = (
                    "Summarise the customer's return reason in one "
                    "short sentence. Do not add explanations.\n\n"
                    f"Customer message: {state['message']}"
                )

                out = await llm.ainvoke(prompt, config=config)
                reason = out.content.strip() or reason

            except Exception:
                pass

        return {
            "order_id": order_id,
            "reason_text": reason
        }

    async def lookup(state: State, config) -> State:
        if not state.get("order_id"):
            return {"order": None}

        sql = (
            "SELECT order_id, category, amount_inr, delivered_date, status "
            "FROM orders "
            f"WHERE order_id = '{state['order_id']}'"
        )

        raw = await tools["read_query"].ainvoke(
            {"query": sql},
            config=config
        )

        rows = ast.literal_eval(_text(raw).strip() or "[]")

        return {"order": rows[0] if rows else None}

    async def verify(state: State, config) -> State:
        order = state.get("order")

        if not state.get("order_id"):
            return {
                "verdict": {
                    "eligible": False,
                    "reason": "No order ID found in the message."
                }
            }

        if not order:
            return {
                "verdict": {
                    "eligible": False,
                    "reason": f"Order {state['order_id']} not found."
                }
            }

        result = await tools["verify_return_policy"].ainvoke(
            {
                "category": order["category"],
                "amount_inr": order["amount_inr"],
                "delivered_date": order["delivered_date"],
                "status": order["status"]
            },
            config=config
        )

        return {"verdict": _as_dict(result)}

    def route(state: State) -> str:
        if state["verdict"].get("eligible"):
            return "auto_approve"

        return "human_escalate"

    async def _log(
        state: State,
        config,
        decision: str
    ) -> State:

        result = await tools["log_ticket_decision"].ainvoke(
            {
                "order_id": state.get("order_id") or "UNKNOWN",
                "decision": decision,
                "reason": state["verdict"]["reason"]
            },
            config=config
        )

        return {
            "decision": decision,
            "ticket_id": _as_dict(result).get("ticket_id")
        }

    async def auto_approve(state: State, config) -> State:
        return await _log(state, config, "approved")

    async def human_escalate(state: State, config) -> State:
        return await _log(state, config, "escalated")

    async def respond(state: State, config) -> State:
        """Create a clean, reliable customer-facing response."""

        decision = state["decision"]
        order_id = state.get("order_id") or "your order"
        reason = state["verdict"]["reason"]

        if decision == "approved":
            reply = (
                f"Good news! Your refund request for {order_id} "
                "has been approved. Thank you for shopping with us!"
            )

        else:
            reply = (
                f"Your request for {order_id} has been escalated "
                f"to our human support team for review. Reason: {reason}"
            )

        return {"reply": reply}

    graph = StateGraph(State)

    for name, function in [
        ("extract", extract),
        ("lookup", lookup),
        ("verify", verify),
        ("auto_approve", auto_approve),
        ("human_escalate", human_escalate),
        ("respond", respond)
    ]:
        graph.add_node(name, function)

    graph.add_edge(START, "extract")
    graph.add_edge("extract", "lookup")
    graph.add_edge("lookup", "verify")

    graph.add_conditional_edges(
        "verify",
        route,
        {
            "auto_approve": "auto_approve",
            "human_escalate": "human_escalate"
        }
    )

    graph.add_edge("auto_approve", "respond")
    graph.add_edge("human_escalate", "respond")
    graph.add_edge("respond", END)

    return graph.compile()


async def run_request(
    graph,
    message: str,
    session_id: str,
    use_langfuse: bool = True
) -> dict:

    callbacks = []
    handler = None

    if use_langfuse:
        handler = get_langfuse_handler()

        if handler:
            callbacks = [handler]

    config = {
        "callbacks": callbacks,
        "recursion_limit": RECURSION_LIMIT,
        "run_name": "refund-request",
        "metadata": {
            "langfuse_session_id": session_id,
            "langfuse_tags": [
                "refund-agent",
                "gatekeeper"
            ]
        }
    }

    state = await graph.ainvoke(
        {"message": message},
        config=config
    )

    if handler:
        try:
            from langfuse import get_client

            langfuse = get_client()
            trace_id = getattr(handler, "last_trace_id", None)

            state["trace_id"] = trace_id

            if trace_id:
                langfuse.create_score(
                    trace_id=trace_id,
                    name="decision",
                    value=state["decision"],
                    data_type="CATEGORICAL"
                )

            langfuse.flush()

        except Exception as error:
            print(f"[langfuse warning] {error}")

    return state
