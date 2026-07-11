from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .models import load_config
from .runner import expected_ids, run
from .validation import validate_results


def main() -> None:
    parser = argparse.ArgumentParser(prog="qwen36-bench")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run"); p_run.add_argument("config"); p_run.add_argument("--root", default="."); p_run.add_argument("--retry-errors", action="store_true")
    p_val = sub.add_parser("validate"); p_val.add_argument("results"); p_val.add_argument("--config")
    p_env = sub.add_parser("capture-env"); p_env.add_argument("output")
    args = parser.parse_args()
    if args.command == "run":
        report = asyncio.run(run(load_config(args.config), Path(args.root), args.retry_errors))
    elif args.command == "validate":
        expected = expected_ids(load_config(args.config)) if args.config else None
        report = validate_results(Path(args.results), expected)
    else:
        from .environment import write_environment
        write_environment(Path(args.output)); report = {"written": args.output}
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.command == "validate" and not report["valid"]:
        raise SystemExit(1)
