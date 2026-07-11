#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stage2_validator", ROOT / "scripts/validate_stage2.py")
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(validator)

BASES = {
    "gx10-q4km-mtp-off": ROOT / "configs/gx10-gguf-q4km-smoke.json",
    "m2max-q4km-mtp-on": ROOT / "configs/m2max-gguf-q4km-mtp-smoke.json",
}


def suite_prompts(suite: str) -> list[str]:
    data = json.loads((ROOT / f"tasks/{suite}/cases.json").read_text())
    return [validator.prompt(case, data.get("tools")) for case in data["cases"]]


def main() -> None:
    output_dir = ROOT / "configs/stage2"
    for label, base_path in BASES.items():
        base = json.loads(base_path.read_text())
        for suite, cap in (("tools", 256), ("retrieval", 128)):
            prompts = suite_prompts(suite)
            for seed in (11, 22, 33):
                config = json.loads(json.dumps(base))
                config["name"] = f"stage2-{label}-{suite}-4k-seed{seed}"
                config["generation"].update(
                    {"seed": seed, "max_tokens": cap, "temperature": 0, "top_p": 1}
                )
                config["workload"].update(
                    {
                        "prompts": prompts,
                        "repetitions": 1,
                        "warmup_repetitions": 1,
                        "cache_state": "cold_prompt",
                    }
                )
                config["tags"].update(
                    {
                        "suite": f"stage2-{suite}",
                        "stage": "2",
                        "seed": str(seed),
                        "context_label": "4k",
                        "quality_task": f"{suite}-v1",
                        "mtp": "on" if label.endswith("on") else "off",
                    }
                )
                output = output_dir / f"{label}-{suite}-4k-seed{seed}.json"
                output.write_text(json.dumps(config, indent=2) + "\n")
                print(output)


if __name__ == "__main__":
    main()
