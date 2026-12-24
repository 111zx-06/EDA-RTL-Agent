"""Shared append-only live API reservations. All amounts are integer micro-yuan."""
import fcntl
import json
import os
from contextlib import contextmanager
from time import time
from uuid import uuid4


class Ledger:
    def __init__(self, root, cap):
        self.path = root / "calls.jsonl"
        self.cap = int(cap * 1_000_000)
        if not 0 < self.cap <= 10_000_000:
            raise ValueError("Budget must be in (0,10]")

    @contextmanager
    def locked(self):
        with self.path.open("a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            pending, spent, seen, stopped = {}, 0, set(), False
            for line in f:
                row = json.loads(line)
                key = row["id"]
                if row["op"] == "reserve":
                    seen.add(key)
                    pending[key] = row
                elif row["op"] == "settle":
                    pending.pop(key)
                    spent += row["cost"]
                else:
                    stopped = True
            state = dict(spent=spent, reserved=sum(r["cost"] for r in pending.values()),
                         halted=stopped, cap=self.cap)
            def append(row):
                f.write(json.dumps(dict(row, at=time()), ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            yield state, pending, seen, append

    def balance(self):
        with self.locked() as (state, *_):
            return state

    def reserve(self, key, inputs, outputs, meta):
        with self.locked() as (s, _, seen, append):
            cost = 2 * inputs + 8 * outputs
            if key in seen or min(inputs,outputs) < 0:
                raise ValueError("Duplicate request or negative tokens")
            if s["halted"] or s["spent"] + s["reserved"] + cost > self.cap:
                append(dict(op="halt", id=key, reason="limit", meta=meta))
                return False
            append(dict(op="reserve", id=key, cost=cost, meta=meta, inputs=inputs, outputs=outputs))
            return True

    def settle(self, key, usage):
        with self.locked() as (_, pending, _, append):
            if key not in pending:
                raise ValueError("Unreserved request")
            p, c = ((usage or {}).get(k) for k in ("prompt_tokens","completion_tokens"))
            if not isinstance(p,int) or p <= 0 or not isinstance(c,int) or c < 0:
                append(dict(op="halt", id=key, reason="unconfirmed usage"))
                return
            cost = 2*p + 8*c
            append(dict(op="settle", id=key, cost=cost, **usage))
            if cost > pending[key]["cost"]:
                append(dict(op="halt", id=key, reason="usage exceeded estimate"))


def instrument(client, ledger, task):
    """Wrap the SDK call, leaving both versions' prompt and response paths intact."""
    resource = client._client.chat.completions
    client._client.max_retries = 0
    client.config.deepseek_max_retries = 0
    create = resource.create
    count = 0

    def call(**kw):
        nonlocal count
        if kw.get("model") != "deepseek-flash" or kw.get("reasoning_effort") != "none":
            raise ValueError("Unexpected request configuration")
        count += 1
        key = uuid4().hex
        # Byte envelope plus allowance for template and role delimiters.
        upper = len(json.dumps(kw["messages"], ensure_ascii=False).encode()) + 256
        meta = dict(task, call=count, model=kw["model"], effort=kw["reasoning_effort"])
        if not ledger.reserve(key, upper, kw["max_tokens"], meta):
            raise RuntimeError("Global cost gate")
        usage = None
        try:
            response = create(**kw)
            if response.usage is not None:
                usage = dict(prompt_tokens=response.usage.prompt_tokens,
                             completion_tokens=response.usage.completion_tokens,
                             model=response.model, finish=response.choices[0].finish_reason)
            if not usage or not usage["prompt_tokens"]:
                raise RuntimeError("Missing provider usage")
            return response
        finally:
            ledger.settle(key, usage)
    resource.create = call
