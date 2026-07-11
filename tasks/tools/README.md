# Deterministic tool-call fixtures

`cases.json` fixes tool schemas and single, parallel, and prior-tool-result transcripts. Emit prompts with:

```bash
python scripts/validate_stage2.py tools /dev/null --emit-prompts
```

A response must be JSON with only `tool_calls`. Each call must use the OpenAI envelope `{"id":"...","type":"function","function":{"name":"...","arguments":"{...}"}}`. Arguments must be a JSON **string** and satisfy the fixed schema; call order and semantic arguments must exactly match the key. IDs may vary. Score JSONL using `python scripts/validate_stage2.py tools results.jsonl`.
