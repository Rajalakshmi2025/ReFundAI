# How it works (plain English - read this before recording the video)

## One-sentence story
"A refund-desk agent that uses a small local AI only to read and write text, while a strict Python
gatekeeper makes the actual approve/escalate decision - so it is never wrong about money."

## Why the design is like this
Small 4B AI models are good at reading messages but bad at following rules exactly. So the AI never
decides. The rules (return window, amount limit, non-returnable items) live in plain Python
(`src/agent/policy.py`). This is the "Gatekeeper / Policy-Routing Graph" pattern from the assignment.

## The 5 steps (LangGraph, `src/agent/graph.py`)
1. **extract** - finds the order id (like ORD-1001) in the message; the AI writes a one-line reason.
2. **lookup** - asks the official **SQLite MCP server** for that order from the database.
3. **verify** - calls our own **FastMCP** tool `verify_return_policy` -> eligible yes/no + reason.
4. **route** - plain Python: eligible -> `auto_approve`, otherwise -> `human_escalate`. Either one calls the
   FastMCP tool `log_ticket_decision`, which saves a ticket and (if approved) marks the order refunded.
5. **respond** - the AI writes a polite reply. The decision is already locked; the AI can't change it.

Only 3 tools are used (`read_query`, `verify_return_policy`, `log_ticket_decision`), below the limit of 4,
and `recursion_limit=6` so it can never loop forever.

## Words you should be able to explain
- **MCP** (Model Context Protocol): a standard way for an AI app to use outside tools (a database, a file system).
  The app starts each MCP server as a small helper program and talks to it ("stdio").
- **FastMCP**: a Python library that lets us write our own MCP tools in a few lines (`src/agent/mcp_server.py`).
- **LangGraph**: draws the workflow as boxes (nodes) and arrows (edges); here the arrow after `verify` splits in two.
- **Ollama**: runs the model (`qwen3:4b`) on the laptop. `num_ctx=8192` = how much text it can read at once.
- **Langfuse**: a dashboard recording every step: inputs, outputs, time, tokens. Messages of one run share a **session id**.
- **Evaluation**: 15 test orders with known right answers (`eval/dataset.json`). We check (a) approved/escalated is right and
  (b) the database really changed (ticket saved, order marked refunded).

## The 15 test orders (edge cases on purpose)
Exactly on the last allowed day (approve), one day over (escalate), exactly at the amount limit Rs.10,000 (approve),
above limit (escalate), non-returnable (grocery/gift card), not delivered yet, and already refunded.

## Likely questions in an interview
- *Why not let the AI decide?* Small models make arithmetic/date mistakes; money rules must be deterministic.
- *How do you know it works?* 15-case eval with decision accuracy and database-state checks, logged to Langfuse.
- *What failed and how did you fix it?* See `eval/failure_case.md`.
- *What would you improve?* Real database, more categories, a human-review dashboard, better order-id extraction.

## Honest note on tags
Langfuse trace tags are fixed when a run starts, but the decision is only known at the end. So the project adds a
`decision` **score** (approved/escalated) to each trace, which you can filter on in Langfuse.
