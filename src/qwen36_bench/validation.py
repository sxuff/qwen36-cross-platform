from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from typing import Any

from .models import ResultRecord


def read_jsonl(path: Path) -> tuple[list[ResultRecord], list[dict[str, Any]]]:
    valid, invalid = [], []
    if not path.exists():
        return valid, invalid
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            valid.append(ResultRecord.model_validate_json(line))
        except Exception as exc:
            invalid.append({"line": line_no, "error": str(exc)})
    return valid, invalid


def validate_results(path: Path, expected_sample_ids: set[str] | None = None) -> dict[str, Any]:
    rows, invalid = read_jsonl(path)
    counts = Counter(row.sample_id for row in rows)
    grouped: dict[str, list[ResultRecord]] = {}
    for row in rows:
        grouped.setdefault(row.sample_id, []).append(row)
    # Append-only retries are valid only when every earlier attempt failed and
    # the final row's retry counter accounts for the prior attempts.
    duplicates = sorted(
        key for key, attempts in grouped.items()
        if len(attempts) > 1 and not (
            all(attempt.status == "error" for attempt in attempts[:-1])
            and attempts[-1].retry_count >= len(attempts) - 1
        )
    )
    actual = set(counts)
    missing = sorted((expected_sample_ids or set()) - actual)
    unexpected = sorted(actual - (expected_sample_ids or actual))
    run_ids = sorted({row.run_id for row in rows})
    return {"path": str(path), "rows": len(rows), "valid": not invalid and not duplicates and not missing and len(run_ids) <= 1,
            "invalid_rows": invalid, "duplicate_sample_ids": duplicates, "missing_sample_ids": missing,
            "unexpected_sample_ids": unexpected, "run_ids": run_ids}
