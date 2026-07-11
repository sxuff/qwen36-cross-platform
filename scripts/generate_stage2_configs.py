#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = (
    "Implement a production-quality Python LRUCache class without using functools. "
    "Include generic type hints, O(1) get and put operations, capacity validation, "
    "eviction, deletion, containment, length, and a deterministic pytest test suite "
    "in the same response. Return code only."
)
BASES = {
    "gx10": ROOT / "configs/gx10-gguf-q4km-mtp-smoke.json",
    "m2max": ROOT / "configs/m2max-gguf-q4km-mtp-smoke.json",
}


def main() -> None:
    output_dir = ROOT / "configs/stage2"
    output_dir.mkdir(parents=True, exist_ok=True)
    for platform, path in BASES.items():
        base = json.loads(path.read_text())
        for seed in (11, 22, 33):
            config = json.loads(json.dumps(base))
            config["name"] = f"stage2-{platform}-q4km-mtp-4k-seed{seed}-cap1024"
            config["generation"].update(
                {"seed": seed, "max_tokens": 1024, "temperature": 0, "top_p": 1}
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
                    "suite": "stage2-screening",
                    "stage": "2",
                    "seed": str(seed),
                    "context_label": "4k",
                    "quality_task": "coding-lru-smoke",
                }
            )
            output = output_dir / f"{platform}-q4km-mtp-4k-seed{seed}-cap1024.json"
            output.write_text(json.dumps(config, indent=2) + "\n")
            print(output)


if __name__ == "__main__":
    main()
