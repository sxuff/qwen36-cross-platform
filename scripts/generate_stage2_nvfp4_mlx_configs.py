#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stage2_validator", ROOT / "scripts/validate_stage2.py")
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(validator)

TARGETS = {
    "gx10-nvfp4-mtp-off": ROOT / "configs/gx10-mtp-control.yaml",
    "gx10-nvfp4-mtp-on": ROOT / "configs/gx10-mtp-smoke.yaml",
    "m2max-mlx3": ROOT / "configs/m2max-mlx3-smoke.json",
    "m2max-mlx4": ROOT / "configs/m2max-mlx4-prime-smoke.json",
    "m2max-mlx6": ROOT / "configs/m2max-mlx6-smoke.json",
    "m2max-mlx8": ROOT / "configs/m2max-mlx8-smoke.json",
}


def load_config(path: Path) -> dict:
    if path.suffix == ".json":
        return json.loads(path.read_text())
    import yaml
    return yaml.safe_load(path.read_text())


def prompts(suite: str) -> list[str]:
    if suite == "coding":
        source = json.loads((ROOT / "configs/stage2/gx10-q4km-mtp-off-atomic-lru-4k-seed11.json").read_text())
        return source["workload"]["prompts"]
    data = json.loads((ROOT / f"tasks/{suite}/cases.json").read_text())
    return [validator.prompt(case, data.get("tools")) for case in data["cases"]]


def main() -> None:
    output_dir = ROOT / "configs/stage2"
    for label, base_path in TARGETS.items():
        base = load_config(base_path)
        for suite, cap in (("coding", 1536), ("tools", 256), ("retrieval", 128)):
            for seed in (11, 22, 33):
                config = json.loads(json.dumps(base))
                config["name"] = f"stage2-{label}-{suite}-4k-seed{seed}"
                config["generation"].update(
                    {"seed": seed, "max_tokens": cap, "temperature": 0, "top_p": 1}
                )
                config["workload"].update(
                    {
                        "prompts": prompts(suite),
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
                    }
                )
                output = output_dir / f"{label}-{suite}-4k-seed{seed}.json"
                output.write_text(json.dumps(config, indent=2) + "\n")
                print(output)


if __name__ == "__main__":
    main()
