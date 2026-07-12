---
license: apache-2.0
task_categories:
  - text-generation
language:
  - en
tags:
  - benchmarking
  - qwen
  - mlx
  - vllm
  - llama-cpp
---

# Qwen3.6 cross-platform benchmark harness

Reproducible infrastructure and retained results for comparing **Qwen3.6-35B-A3B** deployments on an ASUS GX10 and Apple M2 Max. Model weights are not included. Runtime patches, failed configurations, raw responses, resolved configs, and generated reports are retained for auditability.

## Guarantees

- JSON or YAML run configs validated strictly with Pydantic.
- Deterministic run IDs (`run-` + first 20 hex characters of SHA-256 over canonical resolved config).
- Deterministic sample IDs over run ID, prompt, and repetition.
- Append-only JSONL writes with flush + `fsync`; completed samples resume without rerunning.
- Duplicate, malformed, mixed-run, missing, and unexpected sample validation.
- Raw streaming chunks and output text retained.
- Client-observed TTFT and decode timing, server-reported prefill telemetry when available, per-request and aggregate rates, and configured concurrency recorded.
- Linux/NVIDIA and macOS/Apple environment adapters degrade explicitly when commands are absent.
- Generated JSONL plus optional Parquet; reports regenerate from raw files only.

> **Timing note:** OpenAI-compatible streaming exposes client-observed TTFT, not a distinct server-side prefill duration. Prefill duration/rate fields are populated only from server-supplied metrics and are otherwise `null`; TTFT is never used as a prefill proxy. Decode time starts at the first non-empty content delta. Token counts require server usage metadata.

## Layout

- `configs/` versioned run definitions
- `environment/` manually captured/reference environment files
- `src/qwen36_bench/` harness
- `schemas/result-v1.schema.json` canonical result contract
- `tasks/{coding,tools,retrieval,puzzle}/` task-suite contracts
- `raw-results/` append-only run artifacts
- `processed-results/` generated JSONL/Parquet
- `reproductions/` exact reproduction notes/scripts
- `reports/`, `figures/` generated analysis and visuals
- `scripts/regenerate_report.py` raw-to-report pipeline

## Install and test

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test,parquet,figures]'
.venv/bin/pytest
```

## Run

Replace every `REPLACE_*` value with an immutable model/runtime revision. Start an OpenAI-compatible server, then:

```bash
export OPENAI_API_KEY=not-secret-if-server-ignores-it
qwen36-bench run configs/gx10-smoke.yaml --root .
qwen36-bench validate raw-results/<run-id>/results.jsonl --config configs/gx10-smoke.yaml
python scripts/regenerate_report.py --root .
```

Each run writes `config.resolved.json`, `environment.json`, and `results.jsonl` under its deterministic run directory. Re-running the same config resumes. Changed config means changed run ID. Use `--retry-errors` to retry error rows; successful rows are never duplicated.

## Result schema

The authoritative contract is `schemas/result-v1.schema.json`, mirrored by `ResultRecord` in `models.py`. JSONL is canonical. Parquet is a generated projection. Important fields include immutable config/model identity; run/sample IDs; timestamps; complete/error state; prompt and prompt hash; raw SSE chunks; output; finish reason; timing; usage/rates; concurrency; environment reference; and error metadata.

## Fair-comparison checklist

1. Pin the same upstream model revision, tokenizer, chat template, prompts, generation settings, and context limits.
2. Record hardware-specific quantization/runtime differences rather than pretending artifacts are identical.
3. Warm each runtime equally and keep warmups out of measured rows.
4. Run identical repetitions and concurrency levels; retain failures.
5. Validate before generating reports. Never hand-edit result files or generated reports.
6. Populate `reports/compatibility-matrix.md` only from reproduced runs.

## Final artifacts

- `reports/final-technical-report.md`: findings, methodology, results, and limitations
- `reports/mtp-correctness-final.md`: scoped MTP correctness evidence
- `reports/upstream-issue-pr-drafts.md`: unpublished upstream-ready issue/PR drafts
- `reports/puzzle-results.md`: preserved five-seed Puzzle outcomes
- `reports/draft-x-thread.md`: unpublished evidence-linked X thread
- `figures/`: regenerated SVG and PNG charts

Regenerate processed results and every retained chart with:

```bash
python scripts/regenerate_report.py --root .
python scripts/generate_final_figures.py
```

Power, energy, comparable peak-memory, and final concurrency charts are intentionally absent because the retained dataset does not contain defensible comparable measurements for those axes. Missing telemetry is not estimated.
