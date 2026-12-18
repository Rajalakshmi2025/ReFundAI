"""Local FastMCP server with exactly 2 narrowly-typed tools.

Run directly (stdio) - the graph starts it automatically:  python src/agent/mcp_server.py
"""
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fastmcp import FastMCP  # noqa: E402
from policy import check_return  # noqa: E402

DB_PATH = os.environ.get("ORDERS_DB_PATH", str(Path(__file__).resolve().parents[2] / "data" / "orders.db"))

mcp = FastMCP("refund-policy")


@mcp.tool
def verify_return_policy(category: str, amount_inr: int, delivered_date: str, status: str) -> dict:
    """Check if an order is eligible for an automatic refund.
    category: fashion|home|electronics|grocery|digital. delivered_date: YYYY-MM-DD.
    status: delivered|shipped|refunded. Returns eligible (bool), reason, days_since_delivery."""
    return check_return(category, amount_inr, delivered_date, status)


@mcp.tool
def log_ticket_decision(order_id: str, decision: str, reason: str) -> dict:
    """Save the final decision. decision must be 'approved' or 'escalated'.
    Writes a ticket row and updates the order status."""
    if decision not in ("approved", "escalated"):
        return {"ok": False, "error": "decision must be 'approved' or 'escalated'"}
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("INSERT INTO tickets (order_id, decision, reason) VALUES (?,?,?)",
                           (order_id, decision, reason))
        if decision == "approved":
            conn.execute("UPDATE orders SET status='refunded' WHERE order_id=?", (order_id,))
        conn.commit()
        return {"ok": True, "ticket_id": cur.lastrowid}
    finally:
        conn.close()


if __name__ == "__main__":
    mcp.run(show_banner=False)  # stdio
