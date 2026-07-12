# Stage 2 progress checkpoint

Date: 2026-07-11

## Atomic coding

Fixed hidden tests score the implementation independently of generated self-tests.

### GX10 Q4_K_M

Three seeds per configuration. Both MTP variants passed 3/3 hidden functional checks.

| Metric | MTP off | MTP on |
|---|---:|---:|
| Median decode | 70.74 tok/s | 89.75 tok/s |
| Median end-to-end | 9.93 s | 8.22 s |
| Decode change | control | +26.87% |
| End-to-end change | control | -17.24% |
| Natural completion | 3/3 | 3/3 |

Generated lengths differ (691 off, 720 on), so this is an executable-quality-matched comparison, not byte-identical decoding.

### M2 Max Q4_K_M

The initial 768-token cap truncated every result. The final 1,536-token runs finished naturally at 906 tokens and passed 3/3 hidden checks per configuration.

| Metric | MTP off | MTP on |
|---|---:|---:|
| Median decode | 46.19 tok/s | 37.25 tok/s |
| Median end-to-end | 19.95 s | 24.76 s |
| Decode change | control | -19.35% |
| End-to-end change | control | +24.10% |
| Natural completion | 3/3 | 3/3 |

For this workload, native Qwen MTP is a performance regression on Metal and a gain on CUDA.

## Tool-call validity

Three deterministic cases per seed: single call, parallel calls, and multi-turn continuation.

Current runtime states during this screen:

- GX10 Q4_K_M, MTP off: 6/9 case-seed checks passed.
- M2 Max Q4_K_M, MTP on: 9/9 case-seed checks passed.

GX10 passed every single and parallel case but omitted the required top-level `tool_calls` wrapper in all three multi-turn cases. The semantic call and arguments were correct, but the OpenAI envelope was invalid. M2 Max returned the exact required envelope in all cases.

This is a runtime-output divergence under greedy decoding, not a semantic tool-choice failure.

## Retrieval

The first generated fixture was 4,479 tokenized request tokens and correctly failed against a 4,096-token server context. It was reduced deterministically to fit the 4K context budget.

The first not-present prompt did not explicitly define the `UNKNOWN` contract. Both backends produced a verbose explanation and hit the 128-token cap. That evidence is retained as a task-design failure, not scored as model quality.

After fixing the prompt to require exactly `{"answer":"UNKNOWN","citations":[]}` when absent:

- GX10 Q4_K_M, MTP off: 12/12 case-seed checks passed.
- M2 Max Q4_K_M, MTP on: 12/12 case-seed checks passed.

Each seed passed exact retrieval, conflicting current-vs-obsolete distractors, multi-hop retrieval, and not-present detection with exact citations.

## Method lessons

1. Output caps are part of benchmark correctness. A truncated correct implementation is not a model failure.
2. Hidden tests must score code independently from generated self-tests.
3. Tool-call envelopes must be scored separately from semantic tool choice and arguments.
4. Retrieval fixtures must be tokenized against the actual runtime, not estimated from bytes.
5. A not-present scoring contract must be explicit in the prompt.
6. MTP performance is backend-dependent even with identical acceptance quality and artifacts.
7. Failed fixture designs remain in raw evidence and are not silently replaced.

## NVFP4 and MLX screening

### GX10 official NVIDIA NVFP4, Marlin fallback

Three seeds per configuration. Both MTP variants passed 3/3 atomic coding checks and 12/12 retrieval checks.

| Suite/metric | MTP off | MTP on |
|---|---:|---:|
| Coding median decode | 29.84 tok/s | 89.17 tok/s |
| Coding median E2E | 22.02 s | 7.98 s |
| Tool validity | 8/9 | 6/9 |
| Retrieval | 12/12 | 12/12 |

MTP produced a large speed gain while preserving executable coding and retrieval quality. Tool envelope validity was less stable: MTP-off omitted the top-level `tool_calls` wrapper in one multi-turn seed, while MTP-on omitted it in all three. The semantic tool and arguments remained correct.

### M2 Max MLX 4-bit

- Atomic coding: 3/3, median 76.01 tok/s, median 9.08 s E2E.
- Tool validity: 6/9. Every multi-turn response omitted the top-level `tool_calls` wrapper.
- Retrieval: 12/12.

### M2 Max MLX 3-bit

- Atomic coding: 0/3. Every output contained a class-scope `self` reference and failed collection with `NameError`.
- Tool validity: 3/9. Parallel calls chose the correct tools but copied the entire instruction into the event title; multi-turn calls omitted the top-level wrapper.
- Retrieval: 9/12. Exact answers were correct, but citations were emitted as `"[d17]"` instead of `"d17"` in every seed.
- Median coding decode was 67.15 tok/s, but this speed is not Pareto-relevant because executable quality failed.

MLX 3-bit is therefore dominated by MLX 4-bit in the current Stage 2 screen: slower observed coding decode and materially worse executable/tool/retrieval correctness.

### M2 Max MLX 6-bit

- Atomic coding: 3/3, median 51.00 tok/s, median 18.07 s E2E.
- Tool validity: 6/9. Every multi-turn response omitted the top-level wrapper.
- Retrieval: 12/12.

### M2 Max MLX 8-bit

- Atomic coding: 3/3, median 36.82 tok/s, median 19.04 s E2E.
- Tool validity: 6/9. Every multi-turn response omitted the top-level wrapper.
- Retrieval: 9/12. Every distractor answer was correct (`7319`), but citations were formatted as `"[d23]"` rather than `"d23"`.

### Mac 4K Pareto decision

| Quantization | Coding | Coding decode | Tools | Retrieval |
|---|---:|---:|---:|---:|
| MLX 3-bit | 0/3 | 67.15 tok/s | 3/9 | 9/12 |
| MLX 4-bit | 3/3 | 76.01 tok/s | 6/9 | 12/12 |
| MLX 6-bit | 3/3 | 51.00 tok/s | 6/9 | 12/12 |
| MLX 8-bit | 3/3 | 36.82 tok/s | 6/9 | 9/12 |

MLX 4-bit dominates 3, 6, and 8-bit in this 4K screen: it is faster, smaller than 6/8-bit, and has equal or better measured correctness. MLX 4-bit advances to 32K. MLX 3/6/8-bit remain as controls and should not receive the full expensive matrix unless long-context memory behavior changes the Pareto frontier.

## 32K retrieval checkpoint

The 32K fixture uses 30,392 to 31,946 actual tokenizer-reported input tokens per request. It covers exact, current-vs-obsolete distractor, multi-hop, and not-present retrieval. Three seeds were run with no harness warm-up. GX10 vLLM reported `enable_prefix_caching=False`. The final Mac server used `--prompt-cache-size 0`.

An earlier Mac trial used one warm-up repetition. Its first measured request reused the warm prompt and showed an invalid 0.35 s TTFT. That raw run is retained but excluded from the cold-prompt summary.

| Candidate | Accuracy | Median TTFT | TTFT min-max | Median decode | Median E2E |
|---|---:|---:|---:|---:|---:|
| GX10 NVFP4 Marlin fallback + vLLM MTP | 12/12 | 7.51 s | 7.26-58.53 s | 77.61 tok/s | 7.83 s |
| M2 Max MLX 4-bit | 12/12 | 118.07 s | 74.39-230.28 s | 38.69 tok/s | 118.78 s |

The GX10 first cold request took 58.53 s, then stabilized near 7.3-8.0 s without prefix caching. This is reported as cold-start variability, not discarded. The Mac completed every request correctly but showed major run-order/thermal variability: per-request TTFT ranged from 74.39 to 230.28 s. The current evidence supports a large 32K prefill advantage for GX10, but the Mac needs a cooled/rebooted five-seed confirmation before a final ratio is published.

## 128K GX10 retrieval screen

The Stage 3 fixture uses 123,416 to 129,866 actual input tokens. GX10 ran the official NVIDIA NVFP4 checkpoint through patched vLLM, Marlin weight-only fallback, native Qwen MTP, eager execution, one sequence, and disabled prefix caching.

Three seeds completed all four cases:

- Retrieval accuracy: 12/12.
- Median TTFT: 45.70 s (43.36-92.48 s).
- Median decode: 40.56 tok/s (33.54-46.13 tok/s).
- Median E2E: 46.42 s (44.04-93.11 s).

The first fully cold 126,650-token request took 92.48 s. The remaining requests stabilized near 43-49 s. Exact, distractor, multi-hop, and not-present answers and citations remained correct.

The Mac was rebooted, allowed to settle, and then rerun with MLX 4-bit, `--prompt-cache-size 0`, no harness warm-up, and an 1,800-second request timeout. Earlier 300- and 900-second attempts timed out and are retained as failed-run evidence. The final three-seed 128K set completed 12 requests:

- Strict retrieval/citation score: 9/12.
- Semantic answer accuracy: 12/12.
- All three strict failures were the same citation-format defect on the distractor case: `["[d23]"]` instead of `["d23"]`.
- Actual prompt tokens: 123,416-129,866.
- Median TTFT: 552.79 s (498.45-600.93 s).
- Median decode: 28.66 tok/s (24.39-29.53 tok/s).
- Median E2E: 553.76 s (499.49-601.56 s).

This replaces the earlier environment blocker with a controlled post-reboot result. The Mac 256K matrix was prepared but did not run overnight; no 256K Mac success, OOM, or unsupported classification is claimed.

## 256K GX10 retrieval screen

After increasing the vLLM context limit to 262,144, the deterministic Stage 3 requests contained 239,696 to 252,266 actual input tokens. The runtime remained patched vLLM with the official NVIDIA NVFP4 checkpoint, Marlin weight-only fallback, native Qwen MTP, eager execution, one sequence, and disabled prefix caching.

Three seeds completed all four cases:

- Retrieval accuracy: 12/12.
- Median TTFT: 127.45 s (123.01-175.10 s).
- Median decode: 25.62 tok/s (22.45-27.95 tok/s).
- Median E2E: 128.61 s (124.23-176.13 s).

The first fully cold request again carried extra initialization cost. Exact, distractor, multi-hop, and not-present outputs and citations remained correct near the model's advertised 256K context boundary.

### M2 Max MLX 4-bit at 256K

Three configured seeds produced nine completed requests and three retained transport-error rows. Actual completed inputs were 239,696 to 252,266 tokens. The server used `--prompt-cache-size 0`; the harness used no warm-up and an 1,800-second request timeout.

- Completed inference requests: 9/12.
- Semantic answer accuracy among completed requests: 8/9.
- Strict answer-plus-citation accuracy among completed requests: 7/9.
- Median TTFT: 1,541.20 s (1,384.08-1,661.42 s).
- Median decode: 18.95 tok/s (16.13-21.13 tok/s).
- Median E2E: 1,542.13 s (1,385.31-1,661.96 s).

Seed 11 failed the multi-hop answer by stopping after hop one (`Rowan`, `d08`). Seed 22 reached the correct answer (`violet`) but cited only `d31`, omitting the ownership hop `d08`. Seed 33 completed the exact case, then the remaining three requests were retained as `RemoteProtocolError: Server disconnected without sending a response`. The MLX server remained listening and memory/thermal checks were healthy afterward, so these rows are classified as transport/runtime failures, not OOM. They were not replaced or excluded from run-completion accounting.

The controlled conclusion is therefore narrower than “Mac passes 256K”: MLX 4-bit can complete individual 239K-252K requests within 64 GB, but this three-seed screen had 75% request completion, 7/9 strict correctness among completed requests, and roughly 23-28 minute TTFT per successful request.
