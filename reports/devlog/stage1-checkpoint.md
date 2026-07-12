# Stage 1 checkpoint: Qwen3.6-35B-A3B cross-platform

Date: 2026-07-11. Local-only. Nothing has been published or uploaded.

## Scope completed

- Inventoried the ASUS Ascent GX10 and Apple M2 Max 64 GB.
- Pinned canonical model and checkpoint revisions.
- Built and tested the configuration-driven harness.
- Tested MLX 3/4/6/8-bit inference on the M2 Max.
- Tested official NVIDIA NVFP4 through vLLM on GX10, including native Qwen MTP on/off.
- Built llama.cpp b9222 for GB10 CUDA SM121 and installed the matching Metal release on macOS.
- Tested the same Bartowski Q4_K_M and Q6_K GGUF artifacts on both systems.
- Verified native Qwen `draft-mtp` correctness on Q4_K_M on both systems.
- Reproduced and retained the vLLM scale-mapping failure and the llama.cpp cross-platform slot/cache crash.
- Regenerated the machine-readable aggregate: 38 raw rows, 30 complete, 8 retained error rows.

## Immutable lineage

Canonical upstream:

```text
Qwen/Qwen3.6-35B-A3B
995ad96eacd98c81ed38be0c5b274b04031597b0
Apache-2.0
```

Official NVIDIA NVFP4:

```text
nvidia/Qwen3.6-35B-A3B-NVFP4
491c2f1ea524c639598bf8fa787a93fed5a6fbce
```

Controlled GGUF artifacts:

```text
bartowski/Qwen_Qwen3.6-35B-A3B-GGUF
5c2410d71524f4f72b023ce8daf7a80528226d5f
Q4_K_M: 22,285,080,192 bytes
          SHA-256 b46fedd33e0bfb0cae308aa3c158d0a4b2c4a1d2185a1ed6f093cdaf39064772
Q6_K:   30,947,309,184 bytes
          SHA-256 a97ef79439194d8ec722bc0b6c316f0c41c0b477b35bbae8177c772ecbb0eb91
Quantizer: llama.cpp b9222 with imatrix

llama.cpp revision: 9a532ae4bab1b164052ce60a738f78538b421c66
GX10 binary SHA-256: 960d4a056836f9c735685225ea0e9b7dba5314b8597513b4f767adc3af23de1c
M2 Max binary SHA-256: 53373482c3113bd7c2ead74a5a34df5aa6eb4ab34225aef659c04831a0e55198
```

The GGUFs retain Qwen native MTP tensors. Ordinary `MXFP4_MOE` GGUF is not NVIDIA NVFP4 and is excluded from pure NVFP4 comparison.

## Runtime findings

### GX10 official NVFP4

The original pinned vLLM combination failed twice:

```text
KeyError: layers.0.mlp.experts.w2_input_scale
```

A minimal runtime mapping patch loaded the unchanged checkpoint and generated correctly. The resulting FP4 execution uses Marlin weight-only fallback:

```text
GPU does not have native support for FP4 computation.
Weight-only FP4 compression will be used.
```

Therefore no current result proves native GB10 FP4 arithmetic.

### llama.cpp b9222 crash

Default multi-slot/cache behavior crashes on both Metal and CUDA during repeated requests:

```text
common_context_seq_rm
server_context_impl::update_slots
server_queue::start_loop
exit 255
```

Stable Stage 1 workaround:

```text
-np 1
--no-cache-prompt
--no-cache-idle-slots
--cache-ram 0
```

This workaround prevents concurrency testing in this pinned runtime. Concurrency 2/4 requires an upstream fix or a verified newer revision.

## Smoke performance observations

These are one-run Stage 1 observations, not final benchmark estimates. The prime task generated 111 identical output tokens in every GGUF comparison.

| System | Format | MTP | TTFT | Decode tok/s | End-to-end |
|---|---|---:|---:|---:|---:|
| GX10 | Q4_K_M | Off | 0.154 s | 71.59 | 1.704 s |
| GX10 | Q4_K_M | On | 0.146 s | 92.32 | 1.348 s |
| GX10 | Q6_K | Off | 0.150 s | 61.21 | 1.964 s |
| M2 Max | Q4_K_M | Off | 0.286 s | 55.02 | 2.303 s |
| M2 Max | Q4_K_M | On | 0.207 s | 58.23 | 2.113 s |
| M2 Max | Q6_K | Off | 0.307 s | 49.03 | 2.571 s |

Single-run Q4_K_M MTP observations:

```text
GX10: +28.95% decode, -20.88% end-to-end
M2 Max: +5.83% decode, -8.25% end-to-end
Acceptance on both: 74 / 76 = 97.37%
Output SHA-256 on/off: b54d75e36e69c4c7a4619440d53db15f801ae40240abd155bb25d785bc38bd37
```

### M2 Max MLX screening observations

Same prime-function prompt, one run each:

| Quantization | TTFT | Decode tok/s | End-to-end | Output |
|---|---:|---:|---:|---|
| MLX 3-bit | 0.359 s | 79.64 | 1.803 s | Valid Python |
| MLX 4-bit | 0.353 s | 80.88 | 1.824 s | Valid Python |
| MLX 6-bit | 0.338 s | 66.13 | 2.016 s | Valid Python |
| MLX 8-bit | 0.409 s | 61.71 | 2.338 s | Valid Python |

No cross-quantization quality conclusion is valid from one coding prompt. MLX 3-bit uses 8-bit gate tensors and is disclosed as such.

## MTP correctness evidence

Patched vLLM official NVFP4:

- Five streaming/non-streaming pairs were byte-identical.
- 930 proposed, 900 accepted, 96.77% cumulative acceptance.
- No malformed SSE, duplicated, skipped, reordered, or corrupted text.
- Prefix-cache test: five identical outputs with a 2,733-token shared prefix.
- Requests 2-5 each reused 1,072 aligned tokens.

llama.cpp GGUF Q4_K_M:

- Native `draft-mtp` initialization observed on CUDA and Metal.
- Deterministic MTP-on/off outputs were byte-identical.
- Each prime request proposed 76 tokens and accepted 74.
- No corruption observed in Stage 1.

## Missing metrics and exclusions

Still `null` unless directly measured:

- comparable system power and energy per output token
- peak unified memory from a synchronized sampler
- KV allocation as a normalized cross-runtime metric
- final cold-load and cold-prompt distributions
- final five-seed variability

Not yet run:

- 32K screening
- 128K/256K long-context retrieval
- concurrency 2/4 under a fixed llama.cpp revision
- complete coding/tool/retrieval/Puzzle quality suites
- MLX native MTP, because no equivalent native-head path is established
- experimental MLX NVIDIA-layout reproduction

## Proposed Stage 2 candidates

Proceed with three seeds at 4K and 32K only after approval:

1. GX10 official NVFP4, patched vLLM, MTP off/on.
2. GX10 GGUF Q4_K_M, llama.cpp, MTP off/on.
3. GX10 GGUF Q6_K as a higher-quality control.
4. M2 Max MLX 3-bit and 4-bit as current speed candidates.
5. M2 Max MLX 6-bit and 8-bit as quality controls.
6. M2 Max GGUF Q4_K_M, MTP off/on.
7. M2 Max GGUF Q6_K as a higher-quality control.

Do not run llama.cpp concurrency 2/4 until the `common_context_seq_rm` defect is fixed or a newer pinned revision passes the reproducer.

## Repository validation

```text
Generated aggregate: 38 rows
Complete rows: 30
Retained error rows: 8
Harness tests: 9 passed
compileall: passed
git diff --check: passed
```

Pytest discovery is scoped to `tests/`, so vendored vLLM sources and standalone executable reproductions are not collected as harness unit tests.
