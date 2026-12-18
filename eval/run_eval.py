"""Runs eval/dataset.json (15 cases) through the agent and scores it.

  python -m eval.run_eval                 # full run: real LLM + Langfuse Dataset run (if keys are set)
  python -m eval.run_eval --no-llm        # fast: skip the LLM, test the gatekeeper logic only
  python -m eval.run_eval --no-langfuse   # don't send anything to Langfuse
Scores: decision_correct (approved vs escalated) and db_state_correct (ticket row + order status).
With Langfuse keys, results appear in Langfuse under Datasets > refund-agent-eval > Runs.
"""
import argparse
import asyncio
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.seed_db import seed  # noqa: E402
from src.agent.graph import build_graph, load_tools, run_request  # noqa: E402
from src.config import DB_PATH, get_llm, langfuse_enabled, new_session_id  # noqa: E402

DATASET = Path(__file__).parent / "dataset.json"
DATASET_NAME = "refund-agent-eval"


def db_state_ok(order_id: str, expected_decision: str, expected_status: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    try:
        t = conn.execute("SELECT decision FROM tickets WHERE order_id=?", (order_id,)).fetchall()
        s = conn.execute("SELECT status FROM orders WHERE order_id=?", (order_id,)).fetchone()
    finally:
        conn.close()
    return bool(len(t) == 1 and t[0][0] == expected_decision and s and s[0] == expected_status)


def _get(obj, key):
    """Dataset items can be objects (Langfuse) or dicts (local data)."""
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key)


def print_row(order_id, expected, got, d_ok, b_ok):
    print(f"{order_id:9} {expected:10} {got:10} {'PASS' if d_ok else 'FAIL':9} {'PASS' if b_ok else 'FAIL'}")


def print_summary(ok_dec, ok_db, n):
    print(f"\nDecision accuracy : {ok_dec}/{n} = {100*ok_dec/n:.0f}%")
    print(f"DB state accuracy : {ok_db}/{n} = {100*ok_db/n:.0f}%")


async def run_local(cases, graph) -> tuple[int, int]:
    """No Langfuse: run every case and score it here."""
    session_id = new_session_id("eval")
    ok_dec = ok_db = 0
    for c in cases:
        s = await run_request(graph, c["input"], session_id, use_langfuse=False)
        d_ok = s["decision"] == c["expected_decision"]
        b_ok = db_state_ok(c["id"], c["expected_decision"], c["expected_order_status_after"])
        ok_dec += d_ok
        ok_db += b_ok
        print_row(c["id"], c["expected_decision"], s["decision"], d_ok, b_ok)
    return ok_dec, ok_db


def run_langfuse(cases, graph, data=None) -> tuple[int, int]:
    """Langfuse Dataset run: uploads the 15 cases as a dataset and runs them as one experiment.
    data=None -> use the Langfuse dataset (normal use). data=list -> local data (used for offline testing)."""
    from langfuse import get_client
    from langfuse.experiment import Evaluation

    lf = get_client()
    if data is None:
        try:
            lf.create_dataset(name=DATASET_NAME, description="15 seeded refund edge cases")
        except Exception:
            pass  # already exists
        for c in cases:  # stable ids -> re-running does not create duplicates
            lf.create_dataset_item(
                dataset_name=DATASET_NAME, id=f"refund-case-{c['id']}", input=c["input"],
                expected_output={"decision": c["expected_decision"]},
                metadata={"order_id": c["id"], "expected_order_status_after": c["expected_order_status_after"]})
        dataset = lf.get_dataset(DATASET_NAME)
        runner, kwargs = dataset.run_experiment, {}
    else:
        runner, kwargs = lf.run_experiment, {"data": data}

    session_id = new_session_id("eval")

    async def task(*, item, **_):
        meta = _get(item, "metadata")
        exp = _get(item, "expected_output")
        s = await run_request(graph, _get(item, "input"), session_id, use_langfuse=True)
        ok = db_state_ok(meta["order_id"], exp["decision"], meta["expected_order_status_after"])
        return {"order_id": meta["order_id"], "decision": s["decision"], "db_state_ok": ok, "reply": s["reply"]}

    def decision_correct(*, output, expected_output, **_):
        return Evaluation(name="decision_correct", value=float(output["decision"] == expected_output["decision"]))

    def db_state_correct(*, output, **_):
        return Evaluation(name="db_state_correct", value=float(output["db_state_ok"]))

    result = runner(name="refund-agent-eval", run_name=f"eval-{datetime.now():%Y%m%d-%H%M%S}",
                    task=task, evaluators=[decision_correct, db_state_correct],
                    max_concurrency=1,  # one at a time: all cases share the same database
                    **kwargs)
    ok_dec = ok_db = 0
    for r in result.item_results:
        exp = _get(r.item, "expected_output")["decision"]
        if not r.output:  # task crashed for this item
            print_row(_get(r.item, "metadata")["order_id"], exp, "ERROR", False, False)
            continue
        d_ok = r.output["decision"] == exp
        ok_dec += d_ok
        ok_db += r.output["db_state_ok"]
        print_row(r.output["order_id"], exp, r.output["decision"], d_ok, r.output["db_state_ok"])
    lf.flush()
    if getattr(result, "experiment_url", None):
        print(f"\nLangfuse dataset run: {result.experiment_url}")
    return ok_dec, ok_db


async def _build(no_llm: bool):
    tools = await load_tools()
    return build_graph(tools, None if no_llm else get_llm())


def main(no_llm: bool, no_langfuse: bool) -> bool:
    cases = json.loads(DATASET.read_text(encoding="utf-8"))
    seed()  # fresh DB so the run is repeatable
    graph = asyncio.run(_build(no_llm))
    print(f"{'order':9} {'expected':10} {'got':10} {'decision':9} {'db':5}")
    if langfuse_enabled() and not no_langfuse:
        ok_dec, ok_db = run_langfuse(cases, graph)
    else:
        ok_dec, ok_db = asyncio.run(run_local(cases, graph))
    print_summary(ok_dec, ok_db, len(cases))
    seed()  # leave a clean DB behind
    return ok_dec == len(cases) and ok_db == len(cases)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--no-langfuse", action="store_true")
    a = ap.parse_args()
    sys.exit(0 if main(a.no_llm, a.no_langfuse) else 1)
