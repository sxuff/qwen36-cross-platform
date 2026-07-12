# Qwen3.6-35B-A3B across NVIDIA GB10 and Apple M2 Max

## Final technical report

Evidence label: **tested**. All numbers below come from retained append-only JSONL rows and can be regenerated from this repository. No model weights were uploaded.

- Code and raw evidence: https://github.com/sxuff/qwen36-cross-platform
- Dataset: https://huggingface.co/datasets/tekosML/qwen36-cross-platform-benchmark

## Executive findings

1. **Long-context prefill, not decode, produced the largest platform difference.** At 128K, GX10 median TTFT was 45.70 s versus 552.79 s on M2 Max. At 256K, GX10 median TTFT was 127.45 s versus 1,541.20 s across the nine completed Mac requests.
2. **GX10 completed the 256K retrieval screen cleanly.** Official NVIDIA NVFP4 through patched vLLM, Marlin weight-only fallback, and native Qwen MTP completed 12/12 requests with 12/12 strict retrieval and citation correctness.
3. **M2 Max could execute near-256K MLX 4-bit requests within 64 GB, but not reliably enough to call the path a clean pass.** It completed 9/12 requests. Completed outputs scored 8/9 semantic answers and 7/9 strict answer-plus-citation checks. Three seed-33 requests ended with `RemoteProtocolError` while the server remained alive.
4. **On the Mac, MLX 4-bit dominated the tested 3/6/8-bit variants at 4K.** It was the fastest MLX quantization and had equal or better executable, tool, and retrieval correctness.
5. **Native Qwen MTP was backend-dependent.** Q4_K_M atomic coding improved 26.87% in median decode on GX10 CUDA and regressed 19.35% on M2 Max Metal. The official NVFP4 vLLM path showed a much larger coding speed increase while retaining executable coding and retrieval correctness, but tool-envelope validity worsened.
6. **The requested “NVFP4 on GB10” label needs a qualification.** The measured rows used a runtime mapping patch and vLLM reported a Marlin weight-only fallback. A later control on the same vLLM main commit loaded and generated with upstream `routed_experts.py` unchanged, so the patch is not required on current main. The benchmark still does not prove native GB10 FP4 arithmetic.

## Figures

### Time to first token versus context

![Median TTFT versus context](../figures/ttft-vs-context.png)

### Decode throughput versus context

![Median decode throughput versus context](../figures/decode-vs-context.png)

### Request completion versus context

![Request completion versus context](../figures/request-completion-vs-context.png)

After fetching the sanitized dataset into `data/`, all figures regenerate with `python scripts/generate_final_figures.py --data-root data --output figures`.

## Systems and immutable lineage

### Canonical model

```text
Qwen/Qwen3.6-35B-A3B
revision 995ad96eacd98c81ed38be0c5b274b04031597b0
license Apache-2.0
```

### GX10

```text
ASUS Ascent GX10
NVIDIA GB10, Blackwell SM121
128 GB unified memory
Linux/aarch64
```

Primary checkpoint:

```text
nvidia/Qwen3.6-35B-A3B-NVFP4
revision 491c2f1ea524c639598bf8fa787a93fed5a6fbce
```

Primary runtime:

```text
patched vLLM main
mapping patch retained under reproductions/gx10-vllm-nvfp4-scale-mapping/
Marlin weight-only FP4 fallback
```

### M2 Max

```text
Apple M2 Max
12 CPU cores, 30 GPU cores
64 GB unified memory
macOS/arm64
```

Primary artifact:

```text
MLX affine 4-bit, group size 64, selected gates 8-bit
artifact revision 38740b847e4cb78f352aba30aa41c76e08e6eb46
```

Primary runtime:

```text
mlx-lm 0.31.3 / MLX 0.32.0
native Qwen MTP unavailable and disabled
```

GGUF controls on both systems used the same canonical-lineage Bartowski artifact revision `5c2410d71524f4f72b023ce8daf7a80528226d5f` and llama.cpp b9222 (`9a532ae4bab1b164052ce60a738f78538b421c66`).

## Method

- Configuration-driven runs with deterministic run and sample IDs.
- Append-only JSONL as the source of truth.
- Raw prompts, complete streamed chunks, outputs, commands, revisions, and environment captures retained.
- Three seeds for screening and long-context matrices.
- Five seeds for the preserved Puzzle suite and controlled MTP parity checks.
- Greedy decoding for strict coding, tool, retrieval, and MTP correctness comparisons.
- Original Puzzle sampling preserved at temperature 1.0, top-p 0.95, and a 256-token cap.
- No harness warm-up for final 32K, 128K, and 256K cold-prompt retrieval.
- Prefix caching disabled where supported for long-context comparisons.
- TTFT measured immediately before submission until the first streamed output token.
- Decode throughput excludes prompt tokens.
- Formal prefill throughput remains null because neither API supplied defensible prefill timing telemetry.
- Failed fixtures, timeouts, crashes, and transport errors remain in raw evidence.

## Compatibility findings

### Official NVIDIA NVFP4

Unmodified pinned vLLM failed twice while loading the unchanged official checkpoint:

```text
KeyError: layers.0.mlp.experts.w2_input_scale
```

A minimal runtime-side parameter-name resolver fixed the exploded-expert scale mapping without editing checkpoint tensors. The patched runtime loaded and generated successfully. It then reported:

```text
GPU does not have native support for FP4 computation.
Weight-only FP4 compression will be used.
```

The correct result label is therefore:

```text
official NVIDIA NVFP4 checkpoint through Marlin weight-only fallback
```

### GGUF and llama.cpp

Q4_K_M and Q6_K loaded and generated on CUDA and Metal. llama.cpp b9222 default repeated-request behavior crashed on both systems in the cache/slot lifecycle:

```text
common_context_seq_rm
server_context_impl::update_slots
server_queue::start_loop
exit 255
```

Stable operation required:

```text
-np 1
--no-cache-prompt
--no-cache-idle-slots
--cache-ram 0
```

That workaround prevents a valid llama.cpp concurrency 2/4 result under the pinned revision.

### Non-equivalent and unsupported paths

- Ordinary `MXFP4_MOE` GGUF was not relabeled as NVIDIA NVFP4.
- No equivalent GGUF preserving the official NVIDIA format was established.
- No native Qwen MTP-head path was established in MLX.
- An MLX reproduction of NVIDIA’s NVFP4 layout was not treated as equivalent native execution.

## 4K quality and performance

### GX10 official NVFP4

Three seeds per variant:

| Metric | MTP off | MTP on |
|---|---:|---:|
| Coding hidden tests | 3/3 | 3/3 |
| Coding median decode | 29.84 tok/s | 89.17 tok/s |
| Coding median E2E | 22.02 s | 7.98 s |
| Tool envelope validity | 8/9 | 6/9 |
| Retrieval | 12/12 | 12/12 |

MTP preserved executable coding and retrieval correctness but made top-level tool-call envelope serialization less reliable. The failed tool rows still selected the correct tools and arguments.

### Mac MLX quantization screen

| Quantization | Coding | Median coding decode | Tools | Retrieval |
|---|---:|---:|---:|---:|
| MLX 3-bit | 0/3 | 67.15 tok/s | 3/9 | 9/12 |
| MLX 4-bit | 3/3 | 76.01 tok/s | 6/9 | 12/12 |
| MLX 6-bit | 3/3 | 51.00 tok/s | 6/9 | 12/12 |
| MLX 8-bit | 3/3 | 36.82 tok/s | 6/9 | 9/12 |

MLX 4-bit advanced. MLX 3-bit failed executable code collection in every seed, while MLX 8-bit added brackets inside citation identifiers in every failed distractor case.

## Long-context retrieval

The same deterministic task family covered exact retrieval, conflicting distractors, two-hop retrieval, and not-present detection. Actual token counts, rather than nominal labels, are retained per request.

### 32K cold prompt

Actual input: 30,392-31,946 tokens.

| Candidate | Strict accuracy | Median TTFT | TTFT range | Median decode | Median E2E |
|---|---:|---:|---:|---:|---:|
| GX10 NVFP4 + MTP | 12/12 | 7.51 s | 7.26-58.53 s | 77.61 tok/s | 7.83 s |
| M2 Max MLX 4-bit | 12/12 | 118.07 s | 74.39-230.28 s | 38.69 tok/s | 118.78 s |

An earlier warmed Mac request produced a 0.35 s TTFT. It is retained but excluded from this cold-prompt summary.

### 128K cold prompt

Actual input: 123,416-129,866 tokens.

| Candidate | Completion | Semantic | Strict | Median TTFT | Median decode | Median E2E |
|---|---:|---:|---:|---:|---:|---:|
| GX10 NVFP4 + MTP | 12/12 | 12/12 | 12/12 | 45.70 s | 40.56 tok/s | 46.42 s |
| M2 Max MLX 4-bit | 12/12 | 12/12 | 9/12 | 552.79 s | 28.66 tok/s | 553.76 s |

Every Mac strict failure returned the correct answer and document but formatted the citation as `"[d23]"` instead of `"d23"`.

### 256K screen

Actual completed input: 239,696-252,266 tokens.

| Candidate | Completion | Semantic | Strict | Median TTFT | Median decode | Median E2E |
|---|---:|---:|---:|---:|---:|---:|
| GX10 NVFP4 + MTP | 12/12 | 12/12 | 12/12 | 127.45 s | 25.62 tok/s | 128.61 s |
| M2 Max MLX 4-bit | 9/12 | 8/9 completed | 7/9 completed | 1,541.20 s | 18.95 tok/s | 1,542.13 s |

The Mac completed individual near-256K requests within 64 GB. It did not complete the full matrix reliably. Two completed multi-hop outputs lost either the second hop or one required citation. Three seed-33 rows ended with `RemoteProtocolError: Server disconnected without sending a response`; the server remained listening afterward and no thermal warning or OOM evidence was observed.

## MTP correctness

### Patched vLLM

Five deterministic streaming/non-streaming pairs reconstructed identically. Retained telemetry showed:

```text
proposed draft tokens: 930
accepted draft tokens: 900
acceptance rate: 96.77%
```

Five prefix-cache requests also returned identical outputs while MTP remained active. Direct vLLM MTP-off versus MTP-on byte identity was not established for longer code generation; both implementations were valid but textually different.

### llama.cpp

The controlled Q4_K_M prime-function smoke produced byte-identical MTP-on/off output on CUDA and Metal:

```text
proposed: 76
accepted: 74
acceptance: 97.37%
```

The result is scoped to the one-slot, cache-disabled workaround. See `reports/mtp-correctness-final.md`.

## Preserved Puzzle suite

The original six prompts, validators, five seeds, sampling settings, and 256-token cap were preserved.

| Case | GX10 | M2 Max |
|---|---:|---:|
| Factual | 5/5 | 5/5 |
| Executable Fibonacci | 5/5 | 5/5 |
| Machines reasoning | 0/5 | 0/5 |
| Exact JSON | 5/5 | 5/5 |
| Tool JSON | 5/5 | 5/5 |
| Record-073 retrieval | 5/5 | 5/5 |
| Total | 25/30 | 25/30 |

All ten reasoning failures hit `finish_reason="length"` at exactly 256 tokens before emitting `FINAL: 60`. The scorer correctly marks them failed. This is a preserved-cap instruction-completion result, not proof of wrong arithmetic.

## Reproducibility

Regenerate processed data and reports:

```bash
python scripts/regenerate_report.py --root .
python scripts/generate_final_figures.py
pytest -q
```

Validate the Puzzle rows:

```bash
python scripts/validate_puzzle.py raw-results/<run>/results.jsonl [...]
```

Every raw row includes the run ID, sample ID, canonical model and revision, quantization, runtime revision, seed, prompt, streamed response, metrics, error state, and launch command.

## Missing measurements and limits

The following requested axes are not presented as completed comparisons:

- Comparable peak unified-memory telemetry.
- Defensible synchronized power and energy per token.
- Final concurrency 2/4 results.
- Comparable KV-cache allocation telemetry.
- Native GB10 FP4 arithmetic.
- Native Qwen MTP in MLX.
- Five-seed confirmation of the multi-hour 256K screen.

Power, energy, memory, and concurrency figures are intentionally absent instead of being estimated. llama.cpp concurrency was blocked by the reproduced cache/slot crash. Long-context tests used one sequence to preserve a controlled cold-prompt comparison.

## Operator conclusion

For this model lineage and these pinned runtimes, the GX10’s practical advantage appears when prompt size grows. Decode differences were meaningful but modest compared with the prefill gap. The M2 Max remained competitive for short MLX 4-bit generation and completed individual near-256K prompts, but 128K and 256K cold-prompt TTFT made that path operationally expensive, and the 256K screen exposed both strict-retrieval and transport reliability failures.

The strongest safe claim is not “GB10 runs native FP4.” It is:

> The official NVIDIA NVFP4 checkpoint, through a patched vLLM loader and Marlin weight-only fallback, completed the full 256K retrieval screen on GX10 with 12/12 strict correctness and 127.45 s median TTFT. MLX 4-bit on the 64 GB M2 Max completed 9/12 requests with 1,541.20 s median TTFT across successful requests.
