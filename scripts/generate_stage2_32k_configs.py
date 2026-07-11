#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stage2_validator", ROOT / "scripts/validate_stage2.py")
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(validator)

TARGETS = {
    "gx10-nvfp4-mtp-on": ROOT / "configs/gx10-mtp-smoke.yaml",
    "m2max-mlx4": ROOT / "configs/m2max-mlx4-prime-smoke.json",
}


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.suffix == ".json" else yaml.safe_load(path.read_text())


def main() -> None:
    retrieval = json.loads((ROOT / "tasks/retrieval/cases-32k.json").read_text())
    prompts = [validator.prompt(case) for case in retrieval["cases"]]
    out_dir = ROOT / "configs/stage2"
    for label, path in TARGETS.items():
        base = load(path)
        base["context_tokens"] = 32768
        if label.startswith("gx10"):
            base["full_launch_command"] = base["full_launch_command"].replace("--max-model-len 4096", "--max-model-len 32768")
        else:
            base["full_launch_command"] = base["full_launch_command"].replace("--max-tokens 256", "--max-tokens 2048")
        for seed in (11, 22, 33):
            config = json.loads(json.dumps(base))
            config["name"] = f"stage2-{label}-retrieval-32k-seed{seed}"
            config["generation"].update({"seed": seed, "max_tokens": 128, "temperature": 0, "top_p": 1})
            config["workload"].update(
                {"prompts": prompts, "repetitions": 1, "warmup_repetitions": 0, "cache_state": "cold_prompt"}
            )
            config["tags"].update(
                {
                    "suite": "stage2-retrieval-32k",
                    "stage": "2",
                    "seed": str(seed),
                    "context_label": "32k",
                    "quality_task": "retrieval-32k-v1",
                }
            )
            output = out_dir / f"{label}-retrieval-32k-seed{seed}.json"
            output.write_text(json.dumps(config, indent=2) + "\n")
            print(output)


if __name__ == "__main__":
    main()
