from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from typing import Any

from .client import OpenAIStreamingClient
from .environment import write_environment
from .models import ResultRecord, RunConfig, Timing, Usage, config_sha256
from .validation import read_jsonl, validate_results


def sample_id(config: RunConfig, prompt: str, repetition: int) -> str:
    identity = json.dumps({"run_id": config.run_id, "prompt": prompt, "repetition": repetition}, sort_keys=True, separators=(",", ":"))
    return f"sample-{sha256(identity.encode()).hexdigest()[:24]}"


def expected_ids(config: RunConfig) -> set[str]:
    return {sample_id(config, prompt, rep) for rep in range(config.workload.repetitions) for prompt in config.workload.prompts}


def _number(metrics: dict[str, Any], *names: str) -> float | None:
    """Read an optional numeric server metric without inventing a client-side proxy."""
    pools = [metrics]
    for key in ("metrics", "telemetry", "server_metrics"):
        if isinstance(metrics.get(key), dict):
            pools.append(metrics[key])
    for pool in pools:
        for name in names:
            value = pool.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
    return None


def _integer(metrics: dict[str, Any], *names: str) -> int | None:
    value = _number(metrics, *names)
    return int(value) if value is not None else None


async def run(config: RunConfig, root: Path, retry_errors: bool = False) -> dict[str, Any]:
    run_dir = root / "raw-results" / config.run_id
    result_path = run_dir / "results.jsonl"
    environment_path = run_dir / "environment.json"
    run_dir.mkdir(parents=True, exist_ok=True)
    if not environment_path.exists():
        write_environment(environment_path)
    (run_dir / "config.resolved.json").write_text(json.dumps(config.model_dump(mode="json"), indent=2, sort_keys=True) + "\n")
    prior, invalid = read_jsonl(result_path)
    if invalid:
        raise RuntimeError(f"Refusing to resume invalid JSONL: {invalid}")
    seen = {r.sample_id for r in prior if r.status == "complete" or not retry_errors}
    prior_errors: dict[str, ResultRecord] = {}
    for previous in prior:
        if previous.status == "error":
            prior_errors[previous.sample_id] = previous
    api_key = os.getenv(config.endpoint.api_key_env, "")
    client = OpenAIStreamingClient(config.endpoint.base_url, api_key, config.endpoint.timeout_seconds)
    lock = asyncio.Lock()
    semaphore = asyncio.Semaphore(config.workload.concurrency)
    sequence = len(prior)

    async def one(prompt: str, repetition: int) -> None:
        nonlocal sequence
        sid = sample_id(config, prompt, repetition)
        if sid in seen:
            return
        retry_count = prior_errors[sid].retry_count + 1 if sid in prior_errors else 0
        retry_reason = prior_errors[sid].error if sid in prior_errors else None
        async with semaphore:
            started = datetime.now(timezone.utc).isoformat()
            payload = {"model": config.request_model, "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": config.generation.max_tokens, "temperature": config.generation.temperature,
                       "top_p": config.generation.top_p, "seed": config.generation.seed, **config.generation.extra_body}
            try:
                m = await client.complete(payload)
                ttft_ms = (m.first_token_ns - m.request_start_ns) / 1e6 if m.first_token_ns else None
                decode_ms = (m.response_end_ns - m.first_token_ns) / 1e6 if m.first_token_ns else None
                end_to_end_ms = (m.response_end_ns - m.request_start_ns) / 1e6
                metrics = m.usage
                pt = _integer(metrics, "prompt_tokens")
                ct = _integer(metrics, "completion_tokens", "generated_tokens")
                prefill_rate = _number(metrics, "prefill_tokens_per_second", "prompt_tokens_per_second")
                decode_rate = _number(metrics, "decode_tokens_per_second")
                if decode_rate is None and ct is not None and decode_ms and decode_ms > 0:
                    decode_rate = ct / (decode_ms / 1000)
                aggregate_rate = _number(metrics, "aggregate_tokens_per_second", "total_token_throughput")
                peak_memory = _number(metrics, "peak_memory_gb")
                average_power = _number(metrics, "average_power_watts")
                energy_per_token = _number(metrics, "energy_per_output_token")
                if energy_per_token is None and average_power is not None and ct and end_to_end_ms > 0:
                    energy_per_token = average_power * (end_to_end_ms / 1000) / ct
                proposed = _integer(metrics, "mtp_proposed", "draft_tokens_proposed")
                accepted = _integer(metrics, "mtp_accepted", "draft_tokens_accepted")
                acceptance = _number(metrics, "mtp_acceptance_rate")
                if acceptance is None and proposed and accepted is not None:
                    acceptance = accepted / proposed
                average_draft = _number(metrics, "average_accepted_draft_length", "mean_accepted_draft_length")
                server_prefill_ms = _number(metrics, "prefill_ms", "prompt_ms")
                timing = Timing(request_start_ns=m.request_start_ns, first_token_ns=m.first_token_ns,
                    response_end_ns=m.response_end_ns, ttft_ms=ttft_ms, prompt_ms=server_prefill_ms,
                    decode_ms=decode_ms, end_to_end_ms=end_to_end_ms)
                usage = Usage(prompt_tokens=pt, completion_tokens=ct, total_tokens=_integer(metrics, "total_tokens"),
                    prompt_tokens_per_second=prefill_rate, decode_tokens_per_second=decode_rate,
                    aggregate_tokens_per_second=aggregate_rate)
                status, raw, output, finish, etype, emsg = "complete", {"chunks": m.raw_chunks}, m.text, m.finish_reason, None, None
                corrupted = False
            except Exception as exc:
                now = time.perf_counter_ns()
                timing = Timing(request_start_ns=now, first_token_ns=None, response_end_ns=now, ttft_ms=None, prompt_ms=None, decode_ms=None, end_to_end_ms=0)
                usage = Usage()
                pt = ct = prefill_rate = decode_rate = aggregate_rate = peak_memory = average_power = energy_per_token = None
                proposed = accepted = acceptance = average_draft = None
                status, raw, output, finish, etype, emsg = "error", None, "", None, type(exc).__name__, str(exc)
                corrupted = isinstance(exc, (json.JSONDecodeError, UnicodeError))
            completed = datetime.now(timezone.utc).isoformat()
            error = f"{etype}: {emsg}" if etype else None
            async with lock:
                seq = sequence
                sequence += 1
                row = ResultRecord(
                    run_id=config.run_id, timestamp=completed, system=config.platform_id, model_id=config.model,
                    model_revision=config.model_revision, quantization=config.quantization, runtime=config.runtime,
                    runtime_revision=config.runtime_revision, mtp_enabled=config.mtp_enabled, context_tokens=config.context_tokens,
                    concurrency=config.workload.concurrency, seed=config.generation.seed, prompt_tokens=pt,
                    generated_tokens=ct, ttft_seconds=(timing.ttft_ms / 1000 if timing.ttft_ms is not None else None),
                    prefill_tokens_per_second=prefill_rate, decode_tokens_per_second=decode_rate,
                    aggregate_tokens_per_second=aggregate_rate, peak_memory_gb=peak_memory,
                    average_power_watts=average_power, energy_per_output_token=energy_per_token,
                    mtp_proposed=proposed, mtp_accepted=accepted, mtp_acceptance_rate=acceptance,
                    quality_task=None, quality_score=None,
                    correctness_status="error" if status == "error" else "not_evaluated", error=error,
                    full_launch_command=config.full_launch_command, cache_state=config.workload.cache_state,
                    per_request_ttft_seconds=(timing.ttft_ms / 1000 if timing.ttft_ms is not None else None),
                    per_request_decode_tokens_per_second=decode_rate,
                    per_request_end_to_end_seconds=timing.end_to_end_ms / 1000,
                    output_corrupted=corrupted, retry_count=retry_count, retry_reason=retry_reason,
                    kv_cache_enabled=config.kv_cache_enabled, average_accepted_draft_length=average_draft,
                    sample_id=sid, sequence=seq, status=status, started_at=started, completed_at=completed,
                    config_sha256=config_sha256(config), platform_id=config.platform_id, model=config.model,
                    prompt_sha256=sha256(prompt.encode()).hexdigest(), prompt_text=prompt, raw_response=raw,
                    output_text=output, finish_reason=finish, timing=timing, usage=usage, repetition=repetition,
                    error_type=etype, error_message=emsg, environment_path=str(environment_path.relative_to(root)), tags=config.tags)
                with result_path.open("a", encoding="utf-8") as fh:
                    fh.write(row.model_dump_json() + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())

    # Warmups are intentionally not persisted as benchmark observations.
    for _ in range(config.workload.warmup_repetitions):
        await client.complete({"model": config.request_model, "messages": [{"role": "user", "content": config.workload.prompts[0]}], "max_tokens": 1})
    await asyncio.gather(*(one(prompt, rep) for rep in range(config.workload.repetitions) for prompt in config.workload.prompts))
    return validate_results(result_path, expected_ids(config))
