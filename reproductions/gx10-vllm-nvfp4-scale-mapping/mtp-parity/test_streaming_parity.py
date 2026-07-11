#!/usr/bin/env python3
import hashlib
import json
import time
from pathlib import Path

import requests

URL = "http://gx10.tailnet.invalid:8000/v1/chat/completions"
METRICS = "http://gx10.tailnet.invalid:8000/metrics"
OUT = Path(__file__).resolve().parent
PROMPT = "Write a Python function that returns the first 100 prime numbers. Include type hints and no explanation."
BASE = {
    "model": "qwen36-35b-a3b-nvfp4-mtp",
    "messages": [{"role": "user", "content": PROMPT}],
    "temperature": 0,
    "top_p": 1,
    "seed": 0,
    "max_tokens": 256,
    "chat_template_kwargs": {"enable_thinking": False},
}


def counters():
    wanted = ("spec_decode_num_draft_tokens_total", "spec_decode_num_accepted_tokens_total")
    values = {}
    for line in requests.get(METRICS, timeout=30).text.splitlines():
        for key in wanted:
            if line.startswith("vllm:" + key + "{"):
                values[key] = float(line.rsplit(" ", 1)[1])
    return values


def nonstream(index):
    payload = dict(BASE, stream=False)
    started = time.perf_counter()
    response = requests.post(URL, json=payload, timeout=300)
    elapsed = time.perf_counter() - started
    response.raise_for_status()
    body = response.json()
    text = body["choices"][0]["message"]["content"]
    (OUT / f"nonstream-{index}.json").write_text(json.dumps(body, indent=2))
    return text, body["usage"]["completion_tokens"], elapsed


def stream(index):
    payload = dict(BASE, stream=True, stream_options={"include_usage": True})
    started = time.perf_counter()
    first = None
    chunks = []
    pieces = []
    usage = None
    with requests.post(URL, json=payload, stream=True, timeout=300) as response:
        response.raise_for_status()
        for raw in response.iter_lines(decode_unicode=True):
            if not raw or not raw.startswith("data: "):
                continue
            data = raw[6:]
            chunks.append(data)
            if data == "[DONE]":
                continue
            event = json.loads(data)
            if event.get("usage"):
                usage = event["usage"]
            for choice in event.get("choices", []):
                content = choice.get("delta", {}).get("content")
                if content:
                    if first is None:
                        first = time.perf_counter() - started
                    pieces.append(content)
    elapsed = time.perf_counter() - started
    (OUT / f"stream-{index}.sse.txt").write_text("\n".join(chunks) + "\n")
    return "".join(pieces), (usage or {}).get("completion_tokens"), elapsed, first


before = counters()
rows = []
for index in range(1, 6):
    plain, plain_tokens, plain_elapsed = nonstream(index)
    streamed, stream_tokens, stream_elapsed, ttft = stream(index)
    row = {
        "index": index,
        "equal": plain == streamed,
        "nonstream_sha256": hashlib.sha256(plain.encode()).hexdigest(),
        "stream_sha256": hashlib.sha256(streamed.encode()).hexdigest(),
        "nonstream_tokens": plain_tokens,
        "stream_tokens": stream_tokens,
        "nonstream_elapsed": plain_elapsed,
        "stream_elapsed": stream_elapsed,
        "stream_ttft": ttft,
    }
    rows.append(row)
    print(json.dumps(row))
after = counters()
summary = {
    "before": before,
    "after": after,
    "delta": {key: after[key] - before[key] for key in before},
    "rows": rows,
    "all_equal": all(row["equal"] for row in rows),
    "all_hashes_equal": len({row["nonstream_sha256"] for row in rows} | {row["stream_sha256"] for row in rows}) == 1,
}
(OUT / "streaming-parity-summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
