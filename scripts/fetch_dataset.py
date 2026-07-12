#!/usr/bin/env python3
"""Download the complete public benchmark dataset from Hugging Face."""
from __future__ import annotations

import argparse
from pathlib import Path

REPO_ID = "tekosML/qwen36-cross-platform-benchmark"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data"))
    parser.add_argument("--revision", default="main")
    args = parser.parse_args()
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise SystemExit("Install the dataset extra first: pip install -e '.[dataset]'") from exc
    path = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        revision=args.revision,
        local_dir=args.output,
    )
    print(path)


if __name__ == "__main__":
    main()
