#!/usr/bin/env python3
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HIDDEN_TESTS = '''

def test_hidden_capacity_validation():
    import pytest
    with pytest.raises(ValueError):
        LRUCache(0)
    with pytest.raises(ValueError):
        LRUCache(-1)

def test_hidden_lru_eviction_and_access_refresh():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    cache.put("c", 3)
    assert "a" in cache
    assert "b" not in cache
    assert cache.get("b") is None
    assert cache.get("c") == 3

def test_hidden_update_delete_contains_and_len():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("a", 9)
    assert cache.get("a") == 9
    assert len(cache) == 1
    assert cache.delete("a") is True
    assert cache.delete("a") is False
    assert "a" not in cache
    assert len(cache) == 0
'''


def extract_python(text: str) -> str:
    match = re.search(r"```python\s*(.*?)(?:```|\Z)", text, re.DOTALL)
    return match.group(1) if match else text


def implementation_only(code: str) -> str:
    markers = ["\nimport pytest", "\nclass Test", "\ndef test_"]
    positions = [code.find(marker) for marker in markers if code.find(marker) >= 0]
    return code[: min(positions)] if positions else code


def main() -> None:
    reports = []
    for config_path in sorted((ROOT / "raw-results").glob("run-*/config.resolved.json")):
        config = json.loads(config_path.read_text())
        if config.get("tags", {}).get("suite") not in {
            "stage2-screening",
            "stage2-atomic-coding",
            "stage2-coding",
        }:
            continue
        result_path = config_path.with_name("results.jsonl")
        result = json.loads(result_path.read_text().splitlines()[0])
        output_text = result.get("output_text", "")
        raw_code = extract_python(output_text)
        included_tests = bool(re.search(r"(^|\n)(def test_|class Test|import pytest)", output_text))
        code = implementation_only(raw_code) + HIDDEN_TESTS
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
            "included_requested_tests": included_tests,
            "response_complete": result.get("finish_reason") != "length",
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
