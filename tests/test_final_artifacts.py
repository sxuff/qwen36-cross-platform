import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_preserved_puzzle_contract_and_validators():
    validator = load_script("validate_puzzle")
    cases = json.loads((ROOT / "tasks/puzzle/cases.json").read_text())["cases"]
    assert len(cases) == 6
    by_id = {case["id"]: case for case in cases}
    assert validator.score(by_id["factual"], "FINAL: Paris")
    assert validator.score(by_id["json"], '{"project":"atlas","priority":3,"ready":true,"owners":["Ada","Lin"]}')
    assert validator.score(by_id["tool_format"], '{"tool":"weather","arguments":{"city":"Tokyo","unit":"celsius"}}')
    assert validator.score(by_id["fibonacci"], "def fibonacci(n):\n    out=[]\n    a,b=0,1\n    for _ in range(n):\n        out.append(a)\n        a,b=b,a+b\n    return out")
    long_prompt = validator.prompt(by_id["long_context"])
    assert "Record 073: deployment authorization code KITE-7391" in long_prompt
    assert long_prompt.count("Record ") == 101


def test_final_reports_embed_checked_in_figures():
    report = (ROOT / "reports/final-technical-report.md").read_text()
    for name in (
        "ttft-vs-context.png",
        "decode-vs-context.png",
        "request-completion-vs-context.png",
    ):
        assert (ROOT / "figures" / name).is_file()
        assert f"../figures/{name}" in report
