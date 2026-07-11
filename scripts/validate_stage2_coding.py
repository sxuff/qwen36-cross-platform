#!/usr/bin/env python3
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def extract_python(text: str) -> str:
    match = re.search(r"```python\s*(.*?)(?:```|\Z)", text, re.DOTALL)
    return match.group(1) if match else text


def main() -> None:
    reports = []
    for config_path in sorted((ROOT / "raw-results").glob("run-*/config.resolved.json")):
        config = json.loads(config_path.read_text())
        if config.get("tags", {}).get("suite") != "stage2-screening":
            continue
        result_path = config_path.with_name("results.jsonl")
        result = json.loads(result_path.read_text().splitlines()[0])
        code = extract_python(result.get("output_text", ""))
        with tempfile.TemporaryDirectory(prefix="qwen36-stage2-") as directory:
            test_file = Path(directory) / "test_generated.py"
            test_file.write_text(code)
            proc = subprocess.run(
                [str(ROOT / ".venv/bin/python"), "-m", "pytest", "-q", str(test_file)],
                capture_output=True,
                text=True,
                timeout=30,
            )
        report = {
            "run_id": result["run_id"],
            "platform": config["platform_id"],
            "seed": config["generation"]["seed"],
            "output_sha256": hashlib.sha256(result.get("output_text", "").encode()).hexdigest(),
            "generated_tokens": result.get("generated_tokens"),
            "pytest_exit_code": proc.returncode,
            "quality_score": 1.0 if proc.returncode == 0 else 0.0,
            "stdout": proc.stdout[-4000:],
            "stderr": proc.stderr[-4000:],
        }
        reports.append(report)
    output = ROOT / "processed-results/stage2-coding-validation.json"
    output.write_text(json.dumps(reports, indent=2) + "\n")
    for report in reports:
        print(report["run_id"], report["platform"], report["seed"], report["pytest_exit_code"])


if __name__ == "__main__":
    main()
