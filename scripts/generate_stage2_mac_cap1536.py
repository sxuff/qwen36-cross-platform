#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASES = {
    "m2max-q4km-mtp-on": ROOT / "configs/stage2/m2max-q4km-mtp-on-atomic-lru-4k-seed11.json",
    "m2max-q4km-mtp-off": ROOT / "configs/stage2/m2max-q4km-mtp-off-atomic-lru-4k-seed11.json",
}


def main() -> None:
    output_dir = ROOT / "configs/stage2"
    for label, path in BASES.items():
        base = json.loads(path.read_text())
        for seed in (11, 22, 33):
            config = json.loads(json.dumps(base))
            config["name"] = f"stage2-{label}-atomic-lru-4k-seed{seed}-cap1536"
            config["generation"].update({"seed": seed, "max_tokens": 1536})
            config["tags"]["seed"] = str(seed)
            config["tags"]["cap"] = "1536"
            output = output_dir / f"{label}-atomic-lru-4k-seed{seed}-cap1536.json"
            output.write_text(json.dumps(config, indent=2) + "\n")
            print(output)


if __name__ == "__main__":
    main()
