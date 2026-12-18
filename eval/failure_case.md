# Failure -> Fix write-up (real, reproducible example)

## 1. The failure (BEFORE)
Run the app and type:  `Please refund ORD1001, wrong size`   (customer forgot the dash)

Result: `decision = ESCALATED`, policy reason: "No order id found in the message."
But ORD-1001 is a perfectly valid, eligible order - it should have been APPROVED.
Take a screenshot of the Langfuse trace (`docs/langfuse_traces/failure_before.png`): the `extract` step shows `order_id: None`.

**Root cause:** the order-id pattern in `src/agent/graph.py` only accepts `ORD-1234` (with a dash).
Real customers type `ORD1001`, `ord 1001`, `ord-1001`.

## 2. The fix
In `src/agent/graph.py` replace the line
```python
ORDER_ID_RE = re.compile(r"\bORD-\d{4}\b", re.IGNORECASE)
```
with
```python
ORDER_ID_RE = re.compile(r"\bORD[-\s]?(\d{4})\b", re.IGNORECASE)
```
and in the `extract` function replace
```python
order_id = m.group(0).upper() if m else None
```
with
```python
order_id = f"ORD-{m.group(1)}" if m else None
```

## 3. Prove it (AFTER)
1. In `eval/dataset.json`, change the FIRST case's `"input"` to `"Please refund ORD1001, wrong size"`.
   Run `python -m eval.run_eval` BEFORE the fix: ORD-1001 shows FAIL (escalated instead of approved).
   Apply the fix, run it again: ORD-1001 shows PASS. Screenshot both result tables.
2. Run the app again with the same message -> now `APPROVED`. Screenshot `failure_after.png`.
3. Re-run `python -m eval.run_eval` and note the pass rate.

## 4. What I learned (write 2-3 sentences in your own words)
- ...
