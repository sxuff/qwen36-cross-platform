import json
from pathlib import Path

from qwen36_bench.models import ResultRecord, Timing, Usage
from qwen36_bench.validation import validate_results


def row(sample="sample-a"):
    return ResultRecord(
        run_id="run-" + "a" * 20, timestamp="2026-01-01T00:00:01+00:00", system="test",
        model_id="m", model_revision="r", quantization=None, runtime="x", runtime_revision=None,
        mtp_enabled=None, context_tokens=None, concurrency=1, seed=0, prompt_tokens=1,
        generated_tokens=1, ttft_seconds=0.000001, prefill_tokens_per_second=None,
        decode_tokens_per_second=1_000_000, aggregate_tokens_per_second=None,
        peak_memory_gb=None, average_power_watts=None, energy_per_output_token=None,
        mtp_proposed=None, mtp_accepted=None, mtp_acceptance_rate=None, quality_task=None,
        quality_score=None, correctness_status="not_evaluated", error=None, full_launch_command=None,
        cache_state="cold_prompt", per_request_ttft_seconds=0.000001,
        per_request_decode_tokens_per_second=1_000_000, per_request_end_to_end_seconds=0.000002,
        output_corrupted=False, retry_count=0, retry_reason=None, kv_cache_enabled=None,
        average_accepted_draft_length=None, sample_id=sample, sequence=0, status="complete",
        started_at="2026-01-01T00:00:00+00:00", completed_at="2026-01-01T00:00:01+00:00",
        config_sha256="b" * 64, platform_id="test", model="m", prompt_sha256="c" * 64,
        prompt_text="p", raw_response={"chunks": []}, output_text="o", finish_reason="stop",
        timing=Timing(request_start_ns=1, first_token_ns=2, response_end_ns=3, ttft_ms=.001,
                      prompt_ms=None, decode_ms=.001, end_to_end_ms=.002),
        usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2,
                    decode_tokens_per_second=1_000_000),
        repetition=0, environment_path="env.json")


def test_duplicate_and_missing_detection(tmp_path: Path):
    p = tmp_path / "r.jsonl"
    r = row()
    p.write_text(r.model_dump_json() + "\n" + r.model_dump_json() + "\n")
    report = validate_results(p, {"sample-a", "sample-b"})
    assert not report["valid"]
    assert report["duplicate_sample_ids"] == ["sample-a"]
    assert report["missing_sample_ids"] == ["sample-b"]


def test_invalid_incomplete_row(tmp_path: Path):
    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps({"run_id": "x"}) + "\n")
    report = validate_results(p)
    assert not report["valid"] and report["invalid_rows"][0]["line"] == 1


def test_append_only_error_retry_chain_is_valid(tmp_path: Path):
    complete = row()
    failed_data = complete.model_dump()
    failed_data.update(status="error", correctness_status="error", error="TimeoutError: timed out",
                       error_type="TimeoutError", error_message="timed out", output_text="")
    failed = ResultRecord.model_validate(failed_data)
    retry_data = complete.model_dump()
    retry_data.update(sequence=1, retry_count=1, retry_reason=failed.error)
    retry = ResultRecord.model_validate(retry_data)
    p = tmp_path / "r.jsonl"
    p.write_text(failed.model_dump_json() + "\n" + retry.model_dump_json() + "\n")
    report = validate_results(p, {"sample-a"})
    assert report["valid"]
    assert report["duplicate_sample_ids"] == []
