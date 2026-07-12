# Qwen3.6-35B-A3B on GX10 vs M2 Max

[![CI](https://github.com/sxuff/qwen36-cross-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/sxuff/qwen36-cross-platform/actions/workflows/ci.yml)
[![Dataset](https://img.shields.io/badge/dataset-Hugging%20Face-yellow)](https://huggingface.co/datasets/tekosML/qwen36-cross-platform-benchmark)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Follow on X](https://img.shields.io/badge/Follow-%40filicroval-000000?logo=x&logoColor=white)](https://x.com/filicroval)

A reproducible comparison of the same Qwen3.6-35B-A3B lineage on an ASUS Ascent GX10 and a 64 GB Apple M2 Max. The benchmark covers runtime compatibility, platform-native quantizations, MTP correctness, executable coding, tool calls, deterministic retrieval, and context scaling through 256K.

> This is a comparison of practical deployment paths from the same base lineage, not a pure chip or quantization comparison. The GX10 path used the official NVIDIA NVFP4 checkpoint through patched vLLM and a Marlin weight-only fallback. The Mac path used MLX affine 4-bit.

> **Upstream status:** the measured GX10 rows accurately retain the patched-runtime label. A post-publication control on the same vLLM main commit, with upstream `routed_experts.py` restored unchanged, also loaded the checkpoint and generated correctly. The mapping patch is therefore historical evidence for the older pinned-nightly failure, not a requirement for current vLLM main. See the [compatibility matrix](reports/compatibility-matrix.md) and [upstream confirmation](https://github.com/vllm-project/vllm/issues/44081#issuecomment-4951841724).

## Headline results

1. **128K cold-prompt TTFT was 12.10x lower on GX10.** Median TTFT was 45.70 s on GX10 versus 552.79 s on M2 Max. GX10 scored 12/12 strict retrieval; Mac scored 9/12 strict and 12/12 semantic retrieval.
2. **At 256K, GX10 completed 12/12 requests with 12/12 strict correctness.** M2 Max completed 9/12; successful Mac requests had 1,541.20 s median TTFT and scored 7/9 strict correctness. GX10 median TTFT was 127.45 s.
3. **MTP moved in opposite directions on the same Q4_K_M coding control.** Median decode improved 26.87% on GX10 CUDA and regressed 19.35% on M2 Max Metal, while all 12 controlled coding runs passed executable checks.

![TTFT versus context for Qwen3.6-35B-A3B on GX10 and M2 Max](figures/ttft-vs-context.png)

**Read the full analysis:** [Final technical report](reports/final-technical-report.md)

Other public evidence:

- [Compatibility matrix](reports/compatibility-matrix.md)
- [MTP correctness report](reports/mtp-correctness-final.md)
- [Preserved Puzzle results](reports/puzzle-results.md)
- [Agent working log](reports/devlog/)
- [Complete bulk dataset on Hugging Face](https://huggingface.co/datasets/tekosML/qwen36-cross-platform-benchmark)

## What the benchmark established

- MLX 4-bit dominated the tested MLX 3/6/8-bit variants in the 4K Mac screen.
- Individual 239K to 252K MLX requests fit within 64 GB, but the Mac 256K path showed multi-hop quality failures and three transport failures.
- Native Qwen MTP produced valid, non-corrupted output in the tested vLLM and llama.cpp paths, but its performance effect was backend-dependent.
- The official NVIDIA NVFP4 checkpoint exposed a reproducible vLLM expert-scale mapping failure. A runtime-side patch loaded the unchanged weights.
- The working GX10 path reported Marlin weight-only fallback, not native GB10 FP4 arithmetic.
- llama.cpp b9222 crashed on both CUDA and Metal under default repeated-request cache behavior. Stable testing required one slot with prompt and idle caches disabled.

## Data policy

The GitHub repository intentionally stays small. It contains the harness, sanitized configs, reports, figures, reproductions, and one sanitized sample run. The complete sanitized raw JSONL and generated Parquet/JSONL datasets live on Hugging Face.

Public artifacts replace personal usernames, home paths, hostnames, and Tailscale IPs with stable placeholders. Timing, outputs, task inputs, model/runtime revisions, and quality results are unchanged. The exact pre-redaction evidence is retained offline.

Fetch the complete dataset:

```bash
python -m pip install -e '.[dataset]'
python scripts/fetch_dataset.py --output data/
```

The fetch script downloads immutable files from:

```text
tekosML/qwen36-cross-platform-benchmark
```

No model weights are included. Use the immutable upstream model revisions recorded in the reports and configs.

## Repository layout

```text
configs/                 Versioned benchmark configurations
examples/sample-run/     One sanitized run showing the artifact structure
environment/             Hardware and runtime inventory references
figures/                 Regenerated SVG and PNG charts
reports/                 Final public reports
reports/devlog/          Stage checkpoints and the agent's working log
reproductions/           Minimal upstream bug reproductions and runtime patch
schemas/                 Canonical result schema
scripts/                 Dataset fetch, validation, and figure generation
src/qwen36_bench/        Benchmark harness
tasks/                   Coding, tools, retrieval, and Puzzle contracts
tests/                   Unit and artifact tests
```

## Install and test

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test,parquet,figures]'
.venv/bin/pytest -q
```

## Run a configuration

Start the matching OpenAI-compatible server, then:

```bash
export OPENAI_API_KEY=local
qwen36-bench run configs/<config>.json --root .
qwen36-bench validate raw-results/<run-id>/results.jsonl --config configs/<config>.json
```

Each run writes:

```text
raw-results/<run-id>/config.resolved.json
raw-results/<run-id>/environment.json
raw-results/<run-id>/results.jsonl
```

Run IDs and sample IDs are deterministic. Re-running the same configuration resumes completed samples without duplicating successful rows.

## Regenerate reports and figures

After fetching or generating raw data:

```bash
python scripts/regenerate_report.py --root data
python scripts/generate_final_figures.py --data-root data --output figures
```

The retained public charts cover TTFT, decode throughput, and request completion by context. Power, energy, comparable peak-memory, and final concurrency charts are intentionally absent because the dataset does not contain defensible comparable measurements for those axes.

## Citation

See [CITATION.cff](CITATION.cff) for repository and dataset citation metadata.

## License

Code and original benchmark materials are licensed under [Apache License 2.0](LICENSE). Model checkpoints and third-party runtime components retain their upstream licenses.
