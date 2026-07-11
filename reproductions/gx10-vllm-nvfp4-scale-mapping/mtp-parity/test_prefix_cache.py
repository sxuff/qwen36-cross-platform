#!/usr/bin/env python3
import hashlib
import json
import time
from pathlib import Path

import requests

URL = "http://gx10.tailnet.invalid:8000/v1/chat/completions"
METRICS = "http://gx10.tailnet.invalid:8000/metrics"
OUT = Path(__file__).resolve().parent
SYSTEM = "You are a deterministic Python code generator. Follow the final user instruction exactly. " * 180
PAYLOAD = {
    "model": "qwen36-35b-a3b-nvfp4-mtp-prefix",
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "Return exactly this Python expression and nothing else: sum(range(101))"},
    ],
    "temperature": 0,
    "top_p": 1,
    "seed": 0,
    "max_tokens": 32,
    "chat_template_kwargs": {"enable_thinking": False},
}
KEYS = (
    "prefix_cache_queries_total",
    "prefix_cache_hits_total",
    "prompt_tokens_cached_total",
    "spec_decode_num_draft_tokens_total",
    "spec_decode_num_accepted_tokens_total",
)


def counters():
    values = {}
    for line in requests.get(METRICS, timeout=30).text.splitlines():
        for key in KEYS:
            if line.startswith("vllm:" + key + "{"):
                values[key] = float(line.rsplit(" ", 1)[1])
    return values


before = counters()
rows = []
for index in range(1, 6):
    start = time.perf_counter()
    response = requests.post(URL, json=PAYLOAD, timeout=300)
    elapsed = time.perf_counter() - start
    response.raise_for_status()
    body = response.json()
    text = body["choices"][0]["message"]["content"]
    row = {
        "index": index,
        "elapsed": elapsed,
        "prompt_tokens": body["usage"]["prompt_tokens"],
        "completion_tokens": body["usage"]["completion_tokens"],
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "output": text,
        "counters": counters(),
    }
    rows.append(row)
    (OUT / f"prefix-repeat-{index}.json").write_text(json.dumps(body, indent=2))
    print(json.dumps(row))
after = counters()
summary = {
    "before": before,
    "after": after,
    "delta": {key: after.get(key, 0) - before.get(key, 0) for key in KEYS},
    "rows": rows,
    "all_outputs_equal": len({row["sha256"] for row in rows}) == 1,
}
(OUT / "prefix-cache-summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
