from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, AsyncIterator

import httpx


@dataclass
class StreamMeasurement:
    text: str
    raw_chunks: list[dict[str, Any]]
    finish_reason: str | None
    usage: dict[str, Any]
    request_start_ns: int
    first_token_ns: int | None
    response_end_ns: int


class OpenAIStreamingClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 300):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        self.timeout = timeout

    async def _events(self, response: httpx.Response) -> AsyncIterator[dict[str, Any]]:
        async for line in response.aiter_lines():
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            if payload:
                yield json.loads(payload)

    async def complete(self, payload: dict[str, Any]) -> StreamMeasurement:
        body = dict(payload, stream=True, stream_options={"include_usage": True})
        start = time.perf_counter_ns()
        first = None
        text, chunks, finish, usage = [], [], None, {}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", f"{self.base_url}/chat/completions", headers=self.headers, json=body) as response:
                response.raise_for_status()
                async for chunk in self._events(response):
                    chunks.append(chunk)
                    if chunk.get("usage"):
                        usage.update(chunk["usage"])
                    # Some compatible servers emit telemetry beside usage.
                    for metrics_key in ("metrics", "telemetry", "server_metrics"):
                        if isinstance(chunk.get(metrics_key), dict):
                            usage[metrics_key] = chunk[metrics_key]
                    choices = chunk.get("choices") or []
                    if choices:
                        delta = choices[0].get("delta") or {}
                        token = delta.get("content") or ""
                        if token and first is None:
                            first = time.perf_counter_ns()
                        text.append(token)
                        finish = choices[0].get("finish_reason") or finish
        end = time.perf_counter_ns()
        return StreamMeasurement("".join(text), chunks, finish, usage, start, first, end)
