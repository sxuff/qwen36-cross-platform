# Stage 1 compatibility matrix

Generated from reproduced local runs and retained failure artifacts on 2026-07-11. `Verified` means real generation succeeded, not merely model loading. Performance values remain smoke observations.

| System | Checkpoint / quantization | Runtime | MTP | Status | Evidence / limitation |
|---|---|---|---:|---|---|
| GX10 | NVIDIA official NVFP4 `491c2f1e...` | Original pinned vLLM | Off | Blocked by upstream bug | Reproduced twice: `KeyError: layers.0.mlp.experts.w2_input_scale`; see `reproductions/gx10-vllm-nvfp4-scale-mapping/` |
| GX10 | NVIDIA official NVFP4 `491c2f1e...` | Upstream vLLM main `1bd8f80a...` | Off | Verified with limitation | Post-publication control loaded and returned exact requested text with upstream `routed_experts.py` unchanged; Marlin NVFP4 MoE backend; [upstream confirmation](https://github.com/vllm-project/vllm/issues/44081#issuecomment-4951841724) |
| GX10 | NVIDIA official NVFP4 `491c2f1e...` | Patched vLLM `0.24.0.dev0` | Off | Verified with limitation | `run-802c376b597b2b723d0c`; Marlin weight-only FP4 fallback, not native GB10 FP4 arithmetic |
| GX10 | NVIDIA official NVFP4 `491c2f1e...` | Patched vLLM `0.24.0.dev0` | On | Verified with limitation | `run-8dadd4541f21fc6c4779`; native Qwen MTP active, but base FP4 path remains Marlin fallback |
| GX10 | Bartowski Q4_K_M imatrix `5c2410d...` | llama.cpp b9222 CUDA SM121 | Off | Verified with workaround | `run-7f4c2a32b88b3334128c`; requires one slot and prompt/idle cache disabled |
| GX10 | Bartowski Q4_K_M imatrix `5c2410d...` | llama.cpp b9222 CUDA SM121 | On | Verified with workaround | `run-a5a469f04a9dbabde4c6`; native `draft-mtp`, identical deterministic output |
| GX10 | Bartowski Q6_K imatrix `5c2410d...` | llama.cpp b9222 CUDA SM121 | Off | Verified with workaround | `run-82eead9fb901e0319f09`; requires one slot and prompt/idle cache disabled |
| GX10 | Bartowski Q6_K imatrix `5c2410d...` | llama.cpp b9222 CUDA SM121 | On | Not tested | Q4_K_M already establishes runtime MTP compatibility; Q6_K MTP remains a Stage 2 control candidate |
| GX10 | GGUF preserving NVIDIA NVFP4 | llama.cpp | Not equivalent | No equivalent artifact identified | Ordinary community FP4 GGUF uses `MXFP4_MOE`; it must not be labeled NVIDIA NVFP4 |
| M2 Max | MLX affine 3-bit `15a9d125...` | mlx-lm 0.31.3 / MLX 0.32.0 | Off | Verified | `run-da6300e5ad5bc7ee5167`; gate tensors are 8-bit and disclosed |
| M2 Max | MLX affine 4-bit `38740b84...` | mlx-lm 0.31.3 / MLX 0.32.0 | Off | Verified | `run-e2f4778e5b47f974269f` plus earlier exact-output run `run-5b1be7d33e1131b7e1c4` |
| M2 Max | MLX affine 6-bit `cb7e092e...` | mlx-lm 0.31.3 / MLX 0.32.0 | Off | Verified | `run-96beb459212a0ba771d4` |
| M2 Max | MLX affine 8-bit `e06a74e6...` | mlx-lm 0.31.3 / MLX 0.32.0 | Off | Verified | `run-1a13864223cb2c8aa43e` |
| M2 Max | MLX 3/4/6/8-bit | mlx-lm | Native Qwen MTP | Unsupported / unproven | No native Qwen MTP-head runtime path established; draft-model speculation is not equivalent |
| M2 Max | Experimental MLX NVFP4 layout | MLX | Off | Not equivalent / not run | No evidence of native NVIDIA FP4 execution; must be labeled an experimental layout if implemented |
| M2 Max | Bartowski Q4_K_M imatrix `5c2410d...` | llama.cpp b9222 Metal | Off | Verified with workaround | `run-cc20b82f404be4a2d3db`; one slot and prompt/idle cache disabled |
| M2 Max | Bartowski Q4_K_M imatrix `5c2410d...` | llama.cpp b9222 Metal | On | Verified with workaround | `run-9901019bb8768f686c7b`; native `draft-mtp`, identical deterministic output |
| M2 Max | Bartowski Q6_K imatrix `5c2410d...` | llama.cpp b9222 Metal | Off | Verified with workaround | `run-7dd5308c39773107c228` |
| Both | llama.cpp b9222 default multi-slot/cache behavior | llama.cpp b9222 | Either | Starts but incorrect | Cross-platform fatal `common_context_seq_rm` abort during repeated requests; reproduced on both systems |
| Both | Preserved Puzzle suite | Primary Pareto configurations | GX10 on / Mac off | Verified | Five seeds × six cases per system. Both scored 25/30; the same reasoning case hit the preserved 256-token cap in all seeds. See `reports/puzzle-results.md`. |

## Status vocabulary

- **Verified**: real deterministic generation completed and raw output is retained.
- **Verified with workaround**: generation completed only after a documented runtime workaround.
- **Blocked by upstream bug**: a reproduced runtime defect prevents the intended combination.
- **Starts but incorrect**: process reaches readiness but fails during real requests.
- **Not equivalent**: artifact or execution semantics do not match the requested comparison.
- **Not tested**: valid candidate intentionally deferred under the staged design.
