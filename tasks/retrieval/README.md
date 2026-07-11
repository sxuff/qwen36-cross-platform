# Deterministic ~4K retrieval fixtures

`generate_cases.py` creates four synthetic, immutable cases: exact, distractor/current-vs-obsolete, two-hop, and not-present. Each has 40 documents and no external/contaminable source.

```bash
python tasks/retrieval/generate_cases.py
python scripts/validate_stage2.py retrieval /dev/null --emit-prompts > prompts.jsonl
python scripts/validate_stage2.py retrieval results.jsonl
```

Answers are exact JSON objects with only `answer` and ordered `citations`. The not-present answer is exactly `{"answer":"UNKNOWN","citations":[]}`. Regeneration must leave `cases.json` byte-identical.
