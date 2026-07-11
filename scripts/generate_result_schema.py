#!/usr/bin/env python3
"""Regenerate the checked-in canonical ResultRecord JSON schema."""
from __future__ import annotations

import json
from pathlib import Path

from qwen36_bench.models import ResultRecord


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    schema = ResultRecord.model_json_schema(mode="validation")
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = "https://local.invalid/qwen36/result-v1.schema.json"
    schema["description"] = "Generated from qwen36_bench.models.ResultRecord; JSONL has one object per line."
    destination = root / "schemas" / "result-v1.schema.json"
    destination.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(destination)
