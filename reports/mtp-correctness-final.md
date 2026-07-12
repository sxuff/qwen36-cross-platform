# Final MTP correctness report

## Scope and verdict

This report evaluates native Qwen MTP behavior only for the runtime/artifact combinations retained in this repository.

| Path | Correctness verdict | Scope limit |
|---|---|---|
| Patched vLLM + official NVIDIA NVFP4 checkpoint on GX10 | **Verified with limitations** | MTP activity, deterministic repeatability, streaming parity, prefix-cache stability, executable coding, and retrieval are observed. Direct MTP-on/off byte parity was **not** established for this path. The base FP4 path is Marlin weight-only fallback, not proof of native GB10 FP4 arithmetic. |
| llama.cpp b9222 + Bartowski Q4_K_M GGUF on GX10 CUDA | **Verified with workaround** | Native `draft-mtp` activity and deterministic MTP-on/off byte parity were observed. Stable operation required one slot and all server prompt/idle caching disabled. |
| llama.cpp b9222 + the same Q4_K_M GGUF on M2 Max Metal | **Verified with workaround** | Native `draft-mtp` activity and deterministic MTP-on/off byte parity were observed. The same cache/slot workaround was required. |
| MLX 3/4/6/8-bit paths | **No native Qwen MTP claim** | The repository establishes no equivalent native MTP-head path. Draft-model speculation would not be equivalent evidence. |

The evidence supports a scoped claim that native Qwen MTP generated valid, non-corrupted output in the tested vLLM and llama.cpp paths. It does not support a claim of universal output identity across MTP on/off, native GB10 FP4 execution, or unaffected llama.cpp multi-slot/cache behavior.

## Immutable lineage

```text
Canonical model: Qwen/Qwen3.6-35B-A3B
Canonical revision: 995ad96eacd98c81ed38be0c5b274b04031597b0

Official NVIDIA NVFP4 artifact: nvidia/Qwen3.6-35B-A3B-NVFP4
Artifact revision: 491c2f1ea524c639598bf8fa787a93fed5a6fbce

Controlled GGUF artifact: bartowski/Qwen_Qwen3.6-35B-A3B-GGUF
Artifact revision: 5c2410d71524f4f72b023ce8daf7a80528226d5f
Q4_K_M SHA-256: b46fedd33e0bfb0cae308aa3c158d0a4b2c4a1d2185a1ed6f093cdaf39064772

llama.cpp revision: 9a532ae4bab1b164052ce60a738f78538b421c66
GX10 binary SHA-256: 960d4a056836f9c735685225ea0e9b7dba5314b8597513b4f767adc3af23de1c
M2 Max binary SHA-256: 53373482c3113bd7c2ead74a5a34df5aa6eb4ab34225aef659c04831a0e55198
```

Sources: `reports/devlog/stage1-checkpoint.md` and `reports/compatibility-matrix.md`.

## 1. Patched vLLM on GX10

### Launch configuration

The retained MTP launch command is:

```bash
docker run --gpus all --ipc=host -p 8000:8000 qwen36-vllm-patched:main nvidia/Qwen3.6-35B-A3B-NVFP4 --revision 491c2f1ea524c639598bf8fa787a93fed5a6fbce --served-model-name qwen36-35b-a3b-nvfp4-mtp --trust-remote-code --max-model-len 4096 --gpu-memory-utilization 0.85 --max-num-seqs 1 --enforce-eager --speculative-config '{"method":"mtp","num_speculative_tokens":3,"moe_backend":"triton"}'
```

Source: `configs/gx10-mtp-smoke.yaml`.

The runtime identity retained by that config is:

```text
vLLM main 1bd8f80a643efb5f977469692e458fd9a4fd3b4f + mapping patch 67d306c3eff39bffb654412b637b17e44f45db4a
```

### Observed MTP activity and streaming parity

The exact retained test program is:

```bash
python reproductions/gx10-vllm-nvfp4-scale-mapping/mtp-parity/test_streaming_parity.py
```

It sends five deterministic non-streaming/streaming pairs using `temperature=0`, `top_p=1`, `seed=0`, and the same prompt. The retained summary reports:

```text
spec_decode_num_draft_tokens_total delta: 930.0
spec_decode_num_accepted_tokens_total delta: 900.0
all_equal: true
all_hashes_equal: true
```

All ten reconstructed outputs had SHA-256:

```text
8764123b604a0e59b75a35f447a883d2e7421ce66ae2f72cfdf8e28386f4e6dd
```

This is 900 accepted draft tokens out of 930 proposed (96.77%). The retained SSE and JSON responses showed no malformed SSE, duplicated, skipped, reordered, or corrupted text.

Sources: `mtp-parity/test_streaming_parity.py`, `mtp-parity/streaming-parity-summary.json`, and `reports/devlog/stage1-checkpoint.md`.

### Prefix-cache stability

The exact retained test program is:

```bash
python reproductions/gx10-vllm-nvfp4-scale-mapping/mtp-parity/test_prefix_cache.py
```

Five requests each had a 2,733-token prompt and returned exactly:

```text
sum(range(101))
```

All five outputs had SHA-256:

```text
b558d233cdfb3adfa3f4138345673883e28a6d274a75d1f14b50d558e722157f
```

The retained metric deltas were:

```text
prefix_cache_queries_total: 13665.0
prefix_cache_hits_total: 4288.0
prompt_tokens_cached_total: 4288.0
spec_decode_num_draft_tokens_total: 30.0
spec_decode_num_accepted_tokens_total: 30.0
```

Requests 2-5 each added 1,072 cache hits, while MTP remained active and all outputs remained identical.

Source: `mtp-parity/prefix-cache-summary.json`.

### Executable and long-context checks

Observed Stage 2/3 results for the same official NVFP4 checkpoint through patched vLLM, explicitly labeled Marlin fallback:

- Atomic coding: MTP off 3/3; MTP on 3/3.
- Retrieval at 4K: MTP off 12/12; MTP on 12/12.
- MTP-on retrieval at 32K: 12/12.
- MTP-on retrieval at 128K: 12/12.
- MTP-on retrieval at 256K: 12/12.
- Tool envelope validity at 4K: MTP off 8/9; MTP on 6/9. The failures omitted the required top-level `tool_calls` wrapper; the semantic tool and arguments remained correct.

These results demonstrate executable and retrieval correctness in the tested tasks. They do not justify claiming that MTP never changes serialized output structure.

Source: `reports/devlog/stage2-progress.md`.

### Direct MTP-on/off parity limitation

The retained vLLM MTP-off and MTP-on prime-function outputs differ textually; `mtp-parity/output.diff` shows two different valid implementations. Therefore this report does **not** claim vLLM MTP-on/off byte identity. The stronger observed vLLM claims are streaming/non-streaming identity within the MTP-on service, deterministic repeats, prefix-cache stability, and task-level correctness.

### FP4 execution limitation

The patched runtime reports:

```text
GPU does not have native support for FP4 computation.
Weight-only FP4 compression will be used.
```

Accordingly, all vLLM results in this report are labeled **official NVIDIA NVFP4 checkpoint, Marlin weight-only runtime fallback**. They are not evidence of native GB10 FP4 arithmetic.

## 2. llama.cpp b9222 on CUDA and Metal

### MTP launch commands

GX10 CUDA:

```bash
llama-server -m ~/Models/Qwen3.6-GGUF/Qwen_Qwen3.6-35B-A3B-Q4_K_M.gguf -c 4096 -ngl 99 -np 1 --no-cache-prompt --no-cache-idle-slots --cache-ram 0 --spec-type draft-mtp --spec-draft-n-max 2 --host 0.0.0.0 --port 8000 --jinja --chat-template-kwargs '{"enable_thinking":false}'
```

M2 Max Metal:

```bash
llama-server -m ~/Models/Qwen3.6-GGUF/Qwen_Qwen3.6-35B-A3B-Q4_K_M.gguf -c 4096 -ngl 99 -np 1 --no-cache-prompt --no-cache-idle-slots --cache-ram 0 --spec-type draft-mtp --spec-draft-n-max 2 --host 0.0.0.0 --port 8080 --jinja --chat-template-kwargs '{"enable_thinking":false}'
```

Sources: `configs/gx10-gguf-q4km-mtp-smoke.json` and `configs/m2max-gguf-q4km-mtp-smoke.json`.

### Observed parity

On both CUDA and Metal, llama.cpp initialized native `draft-mtp`. For the deterministic 111-token prime-function request:

```text
proposed: 76
accepted: 74
acceptance: 97.37%
MTP-on/off output SHA-256: b54d75e36e69c4c7a4619440d53db15f801ae40240abd155bb25d785bc38bd37
```

The MTP-on and MTP-off outputs were byte-identical on both platforms. This is the repository's strongest direct MTP parity result.

Source: `reports/devlog/stage1-checkpoint.md`.

### Broader task checks

Stage 2 shows that exact byte identity is not universal across longer generations, but executable correctness was retained:

- GX10 Q4_K_M atomic coding: MTP off 3/3 and MTP on 3/3; generated lengths were 691 and 720 respectively.
- M2 Max Q4_K_M atomic coding: MTP off 3/3 and MTP on 3/3; both finished naturally at 906 tokens.

The observed performance effect was backend-dependent: MTP improved the GX10 CUDA coding run and regressed the M2 Max Metal coding run. This is a performance observation, not a correctness failure.

Source: `reports/devlog/stage2-progress.md`.

### Required b9222 workaround

Without the workaround, repeated real requests caused the server to abort on both platforms. The retained server-side stack summary is:

```text
common_context_seq_rm
server_context_impl::update_slots
server_queue::start_loop
exit 255
```

The retained client-side error sequence is:

```text
RemoteProtocolError: Server disconnected without sending a response.
ConnectError: All connection attempts failed
```

Stable commands add:

```text
-np 1 --no-cache-prompt --no-cache-idle-slots --cache-ram 0
```

This restriction prevents valid concurrency 2/4 testing under revision `9a532ae4bab1b164052ce60a738f78538b421c66`. MTP correctness is therefore verified only under the single-slot, cache-disabled workaround.

Sources: `reports/devlog/stage1-checkpoint.md` and the complete `raw-results/` tree in the [Hugging Face dataset](https://huggingface.co/datasets/tekosML/qwen36-cross-platform-benchmark/tree/main/raw-results).

## Final claim language

Safe claim:

> Native Qwen MTP was active and produced correct, non-corrupted outputs in the tested patched-vLLM and llama.cpp paths. Patched vLLM passed deterministic streaming, repeatability, prefix-cache, executable coding, and retrieval checks; llama.cpp produced byte-identical MTP-on/off output in the controlled smoke task on CUDA and Metal. The vLLM base FP4 path was Marlin weight-only fallback, not native GB10 FP4 arithmetic, and llama.cpp b9222 required a one-slot, cache-disabled workaround because default repeated-request behavior crashed.

Claims not supported by the repository:

- Native GB10 FP4 arithmetic.
- Universal MTP-on/off byte identity in vLLM or across longer tasks.
- Native Qwen MTP in MLX.
- Correct llama.cpp b9222 multi-slot or cache-enabled repeated-request behavior.
- A general quality-equivalence conclusion outside the retained tasks and revisions.
