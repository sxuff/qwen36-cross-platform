#!/usr/bin/env python3
"""Regenerate Parquet and Markdown summaries exclusively from raw JSONL."""
from __future__ import annotations
import argparse, json, statistics
from pathlib import Path


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root", default="."); args=ap.parse_args(); root=Path(args.root)
    rows=[]
    for path in sorted((root/"raw-results").glob("run-*/results.jsonl")):
        rows.extend(json.loads(line) for line in path.read_text().splitlines() if line.strip())
    out=root/"processed-results"; out.mkdir(parents=True, exist_ok=True)
    (out/"results.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    parquet="not generated (install .[parquet])"
    try:
        import pyarrow as pa, pyarrow.parquet as pq
        pq.write_table(pa.Table.from_pylist(rows), out/"results.parquet"); parquet="processed-results/results.parquet"
    except ImportError: pass
    complete=[r for r in rows if r["status"]=="complete"]
    def med(field):
        vals=[r[field] for r in complete if r.get(field) is not None]
        return f"{statistics.median(vals):.3f}" if vals else "n/a"
    report=root/"reports"/"devlog"/"generated-summary.md"; report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(f"# Generated benchmark summary\n\nDo not edit; regenerate with `scripts/regenerate_report.py`.\n\n- Rows: {len(rows)}\n- Complete: {len(complete)}\n- Errors: {len(rows)-len(complete)}\n- Median TTFT (seconds): {med('ttft_seconds')}\n- Median per-request decode (tokens/second): {med('per_request_decode_tokens_per_second')}\n- Median per-request end-to-end (seconds): {med('per_request_end_to_end_seconds')}\n- Median aggregate throughput (tokens/second): {med('aggregate_tokens_per_second')}\n- Parquet: {parquet}\n")
    print(json.dumps({"rows":len(rows),"report":str(report),"parquet":parquet}))
if __name__=="__main__": main()
