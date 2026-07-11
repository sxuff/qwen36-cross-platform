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
