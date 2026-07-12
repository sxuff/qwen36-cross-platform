# GX10 vLLM Qwen3.6 NVFP4 load failure

## Status

Reproduced twice with the same failure. No inference request was reached.

This status applies to the retained older nightly image. On 2026-07-12, a separate control using vLLM main `1bd8f80a643efb5f977469692e458fd9a4fd3b4f` with upstream `routed_experts.py` unchanged loaded the same checkpoint revision and returned the exact requested text `upstream-current-main-ok`. The runtime selected the Marlin NVFP4 MoE backend. The retained mapping patch documents the older failure but is not required on current main. Upstream confirmation: https://github.com/vllm-project/vllm/issues/44081#issuecomment-4951841724

## Hardware

- ASUS Ascent GX10
- NVIDIA GB10, Blackwell SM121
- Linux/aarch64
- 128 GB unified memory

## Model

- Canonical lineage: `Qwen/Qwen3.6-35B-A3B`
- Canonical revision: `995ad96eacd98c81ed38be0c5b274b04031597b0`
- Quantized artifact: `nvidia/Qwen3.6-35B-A3B-NVFP4`
- Artifact revision: `491c2f1ea524c639598bf8fa787a93fed5a6fbce`

## Runtime

The exact image digest, image ID, creation date, and container command are retained in `runtime-and-command.txt`.

## Failure

Both attempts fail during model weight loading:

```text
KeyError: 'layers.0.mlp.experts.w2_input_scale'
```

The model downloads completely. This is not an OOM, network failure, or successful-load/failed-generation case.

## Checkpoint evidence

The safetensors index contains 124,468 tensor names. It uses exploded per-expert Hugging Face names such as:

```text
model.language_model.layers.0.mlp.experts.0.down_proj.input_scale
model.language_model.layers.0.mlp.experts.0.down_proj.weight_scale
model.language_model.layers.0.mlp.experts.0.down_proj.weight_scale_2
```

Counts from the index:

```text
input_scale names:   30,971
weight_scale names:  61,812
w2_input_scale:      0
w2_weight_scale:     0
```

vLLM maps the exploded expert projection to a fused expert parameter, then attempts to access `layers.0.mlp.experts.w2_input_scale`. The fused scale parameter is absent from the parameter dictionary at that point.

## Related upstream work

- vLLM issue #45212 covers missing per-expert NVFP4 scales producing silent zero scale slots. It is related but not identical because this checkpoint has exploded per-expert scale tensors and fails loudly during mapping.
- vLLM PR #41683 fixes an analogous exploded per-expert NVFP4 mapping failure for Gemma 4. Its description explicitly changes expert mapping so `.input_scale` and `.weight_scale_2` suffixes reach fused `w13_*` and `w2_*` parameters.

Relevant links:

- https://github.com/vllm-project/vllm/issues/45212
- https://github.com/vllm-project/vllm/pull/41683

## Classification

Pinned-nightly classification: **blocked by upstream/runtime weight-mapping bug**.

This classification is specific to the pinned image and artifact revisions above. Current main passed the separate control documented in the status section.

## Retained evidence

- `reproduction-2.log`: complete combined logs from the repeated launch
- `runtime-and-command.txt`: immutable image identity and exact container command

No checkpoint was modified and no benchmark result was substituted.
