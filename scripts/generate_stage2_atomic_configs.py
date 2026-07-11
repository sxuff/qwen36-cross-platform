#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = (
    "Return one Python code block implementing only an LRUCache class. Requirements: "
    "generic type hints; positive integer capacity validation; O(1) get and put; get returns "
    "None when absent; access refreshes recency; insertion evicts the least recently used key; "
    "updating refreshes recency; delete returns bool; support `key in cache` and len(cache). "
    "Do not include tests or explanation."
)
BASES = {
    "gx10-q4km-mtp-on": ROOT / "configs/gx10-gguf-q4km-mtp-smoke.json",
    "gx10-q4km-mtp-off": ROOT / "configs/gx10-gguf-q4km-smoke.json",
    "m2max-q4km-mtp-on": ROOT / "configs/m2max-gguf-q4km-mtp-smoke.json",
    "m2max-q4km-mtp-off": ROOT / "configs/m2max-gguf-q4km-smoke.json",
}


def main() -> None:
    output_dir = ROOT / "configs/stage2"
    output_dir.mkdir(parents=True, exist_ok=True)
    for label, path in BASES.items():
        base = json.loads(path.read_text())
        for seed in (11, 22, 33):
            config = json.loads(json.dumps(base))
            config["name"] = f"stage2-{label}-atomic-lru-4k-seed{seed}"
            config["generation"].update(
                {"seed": seed, "max_tokens": 768, "temperature": 0, "top_p": 1}
            )
            config["workload"].update(
                {
                    "prompts": [PROMPT],
                    "repetitions": 1,
                    "warmup_repetitions": 1,
                    "cache_state": "cold_prompt",
                }
            )
            config["tags"].update(
                {
                    "suite": "stage2-atomic-coding",
                    "stage": "2",
                    "seed": str(seed),
                    "context_label": "4k",
                    "quality_task": "coding-lru-atomic-v1",
                    "mtp": "on" if label.endswith("on") else "off",
                }
            )
            output = output_dir / f"{label}-atomic-lru-4k-seed{seed}.json"
            output.write_text(json.dumps(config, indent=2) + "\n")
            print(output)


if __name__ == "__main__":
    main()
