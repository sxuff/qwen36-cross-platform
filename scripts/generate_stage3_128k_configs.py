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


def main() -> None:
    base = yaml.safe_load((ROOT / "configs/gx10-mtp-smoke.yaml").read_text())
    retrieval = json.loads((ROOT / "tasks/retrieval/cases-128k.json").read_text())
    prompts = [validator.prompt(case) for case in retrieval["cases"]]
    base["context_tokens"] = 131072
    base["full_launch_command"] = base["full_launch_command"].replace("--max-model-len 4096", "--max-model-len 131072")
    for seed in (11, 22, 33):
        config = json.loads(json.dumps(base))
        config["name"] = f"stage3-gx10-nvfp4-mtp-on-retrieval-128k-seed{seed}"
        config["generation"].update({"seed": seed, "max_tokens": 128, "temperature": 0, "top_p": 1})
        config["workload"].update(
            {"prompts": prompts, "repetitions": 1, "warmup_repetitions": 0, "cache_state": "cold_prompt"}
        )
        config["tags"].update(
            {
                "suite": "stage3-retrieval-128k",
                "stage": "3",
                "seed": str(seed),
                "context_label": "128k",
                "quality_task": "retrieval-128k-v1",
            }
        )
        output = ROOT / "configs/stage3" / f"gx10-nvfp4-mtp-on-retrieval-128k-seed{seed}.json"
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(config, indent=2) + "\n")
        print(output)


if __name__ == "__main__":
    main()
