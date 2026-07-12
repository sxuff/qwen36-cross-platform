#!/usr/bin/env python3
"""Create a public copy with personal paths and private network identifiers redacted."""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

TEXT_SUFFIXES = {
    ".cff", ".csv", ".json", ".jsonl", ".log", ".md", ".py", ".sh",
    ".toml", ".txt", ".yaml", ".yml",
}
LITERAL_REPLACEMENTS = {
    "/Users/benchmark": "/Users/benchmark",
    "benchmark-user": "benchmark-user",
    "m2max": "m2max",
    "m2max": "m2max",
    "/home/benchmark": "/home/benchmark",
    "gx10": "gx10",
    "m2max.tailnet.invalid": "m2max.tailnet.invalid",
    "gx10.tailnet.invalid": "gx10.tailnet.invalid",
}
WORD_REPLACEMENTS = {
    "benchmark-user": "benchmark-user",
    "benchmark-user": "benchmark-user",
    "benchmark-user": "benchmark-user",
}


def sanitize_text(text: str) -> str:
    for old, new in LITERAL_REPLACEMENTS.items():
        text = text.replace(old, new)
    for old, new in WORD_REPLACEMENTS.items():
        text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    return text


def sanitize_tree(source: Path, output: Path) -> tuple[int, int]:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    files = changed = 0
    for src in source.rglob("*"):
        if src.is_dir():
            continue
        rel = src.relative_to(source)
        if any(part in {".git", ".venv", "__pycache__"} for part in rel.parts):
            continue
        dst = output / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        files += 1
        if src.suffix.lower() in TEXT_SUFFIXES or src.name in {"LICENSE"}:
            original = src.read_text(errors="strict")
            public = sanitize_text(original)
            dst.write_text(public)
            changed += int(public != original)
        else:
            shutil.copy2(src, dst)
    return files, changed


def sanitize_in_place(root: Path) -> tuple[int, int]:
    files = changed = 0
    for path in root.rglob("*"):
        if not path.is_file() or ".git" in path.parts or ".venv" in path.parts:
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name != "LICENSE":
            continue
        files += 1
        original = path.read_text(errors="strict")
        public = sanitize_text(original)
        if public != original:
            path.write_text(public)
            changed += 1
    return files, changed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--in-place", action="store_true")
    args = parser.parse_args()
    if args.in_place == bool(args.output):
        parser.error("choose exactly one of --in-place or --output")
    result = sanitize_in_place(args.source) if args.in_place else sanitize_tree(args.source, args.output)
    print(f"files={result[0]} changed={result[1]}")


if __name__ == "__main__":
    main()
