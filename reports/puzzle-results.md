# Preserved Puzzle task results

Evidence label: **tested**.

The exact six prompts and validator semantics from `/home/ubuntu/work/puzzle_quality_eval.py` were preserved in `tasks/puzzle/cases.json` and `scripts/validate_puzzle.py`. Both primary configurations were run with the original sampling contract: temperature 1.0, top-p 0.95, 256 generated-token cap, and seeds 0-4.

## Configurations

- GX10: official NVIDIA NVFP4 checkpoint, patched vLLM, Marlin weight-only fallback, native Qwen MTP enabled.
- M2 Max: MLX affine 4-bit, MLX/MLX-LM, native Qwen MTP unavailable and disabled.

## Results

| Case | GX10 | M2 Max |
|---|---:|---:|
| Factual | 5/5 | 5/5 |
| Executable Fibonacci | 5/5 | 5/5 |
| Machines reasoning | 0/5 | 0/5 |
| Exact JSON | 5/5 | 5/5 |
| Tool JSON format | 5/5 | 5/5 |
| Record-073 retrieval | 5/5 | 5/5 |
| **Total** | **25/30** | **25/30** |

Median decode across all 30 requests was 82.47 tok/s on GX10 and 83.23 tok/s on M2 Max.

## Failure classification

Every reasoning failure ended with `finish_reason="length"` at exactly 256 generated tokens before reaching the required `FINAL: 60` suffix. The retained partial outputs show correct setup and progress, but the original scorer marks them failed. These are cap-driven instruction-completion failures, not evidence that the arithmetic answer itself was wrong. The cap was not increased because the requirement was to preserve the existing prompt and scoring contract.

Raw outputs remain under the ten `final-{gx10,m2max}-puzzle-seed*` run directories. Regenerate validation with:

```bash
python scripts/validate_puzzle.py raw-results/<run>/results.jsonl [...]
```
