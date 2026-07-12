# What Stage 1 taught us

Stage 1 turned a broad hardware comparison into a reproducible experiment with known-good paths, known-bad paths, and evidence-backed controls.

## Advancement

We started with two machines, several incompatible runtime families, multiple community quantizations, and an unverified assumption that “MTP enabled” meant the same thing everywhere.

We now have:

- One canonical upstream lineage pinned to an immutable revision.
- Exact revisions and sizes for every tested MLX, NVIDIA, and GGUF checkpoint.
- Matching Q4_K_M and Q6_K files on both systems, verified by identical SHA-256 hashes.
- A 61-field append-only result schema, deterministic run IDs, raw SSE retention, resumability, validation, and generated Parquet.
- 38 retained Stage 1 rows: 30 successful and 8 failures preserved as evidence.
- Working native Qwen MTP paths in patched vLLM and llama.cpp.
- Cross-platform deterministic MTP parity evidence.
- A compatibility matrix that distinguishes verified, workaround-required, blocked, unsupported, and non-equivalent configurations.

## Main discoveries

### 1. Official NVIDIA NVFP4 did not work in the original pinned vLLM

The unchanged checkpoint failed twice on a missing scale-name mapping:

```text
KeyError: layers.0.mlp.experts.w2_input_scale
```

A minimal runtime patch fixed the mapping without altering the weights. This isolated the defect to runtime/checkpoint integration rather than the checkpoint itself.

### 2. Working NVIDIA NVFP4 is not using native GB10 FP4 arithmetic

The patched runtime reports Marlin weight-only FP4 fallback. The model works, but the result cannot honestly be marketed as proof of native Blackwell FP4 execution.

This prevents a misleading hardware conclusion and gives Stage 2 the correct evidence label.

### 3. llama.cpp b9222 has a cross-platform repeated-request crash

Default multi-slot and cache behavior aborts in `common_context_seq_rm` on both CUDA and Metal. Successful model loading did not reveal this. Only repeated real inference exposed it.

Stable workaround:

```text
-np 1 --no-cache-prompt --no-cache-idle-slots --cache-ram 0
```

This blocks valid llama.cpp concurrency testing under b9222 and prevents us from publishing invalid concurrency numbers.

### 4. Native Qwen MTP is real and correct on both llama.cpp backends

The Bartowski GGUF contains MTP tensors. llama.cpp initialized `draft-mtp`, produced proposal/acceptance telemetry, and returned byte-identical deterministic outputs with MTP on and off.

For the controlled 111-token smoke task:

```text
GX10:    +28.95% decode, 97.37% acceptance
M2 Max:   +5.83% decode, 97.37% acceptance
```

The acceptance rate was identical, but the speed benefit differed sharply. That points to backend execution cost, not draft quality, as the likely source of the gap. Stage 2 can test that hypothesis with longer outputs and repetitions.

### 5. Quantization speed is runtime and hardware dependent

On the M2 Max MLX path, 3-bit and 4-bit were the fastest smoke candidates. In llama.cpp, Q4_K_M was faster than Q6_K on both machines.

None of this establishes quality equivalence. Stage 1 identified Pareto candidates; Stage 2 must add executable quality scores.

### 6. Several requested comparisons are not equivalent

- `MXFP4_MOE` GGUF is not NVIDIA NVFP4.
- MLX draft-model speculation is not native Qwen MTP-head execution.
- An MLX reproduction of NVIDIA’s layout would not prove native NVIDIA FP4 arithmetic.
- Different fine-tunes or altered templates cannot be treated as quantization controls.

These exclusions protect the benchmark from attractive but invalid comparisons.

## How Stage 1 helped

1. It eliminated configurations that would waste long-context compute.
2. It found two upstream-grade runtime defects before expensive screening.
3. It established deterministic parity gates for MTP correctness.
4. It identified the current speed candidates for each machine.
5. It separated implementation limitations from model quality.
6. It created a raw-data trail that can regenerate every aggregate.
7. It made the next phase narrower, cheaper, and more defensible.

## Stage 2 questions

Stage 2 should answer:

1. Do the smoke speed rankings survive three seeds and longer generation?
2. Does MTP retain its gain at 4K and 32K?
3. Why is the same 97.37% MTP acceptance worth much more on GX10 than M2 Max?
4. What quality is lost by MLX 3-bit and GGUF Q4_K_M versus 6/8-bit controls?
5. Which configurations are Pareto-optimal after executable coding, tool, retrieval, and Puzzle scores?

No Stage 1 number should be presented as a final benchmark result. It is a compatibility and candidate-selection result.
