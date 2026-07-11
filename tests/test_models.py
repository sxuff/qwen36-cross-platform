import json

from qwen36_bench.models import ResultRecord, load_config, config_sha256
from qwen36_bench.runner import expected_ids, sample_id


def test_json_yaml_configs_and_stable_ids():
    a=load_config("configs/gx10-smoke.yaml")
    b=load_config("configs/gx10-smoke.yaml")
    assert a.run_id == b.run_id
    assert a.run_id.startswith("run-") and len(a.run_id)==24
    assert len(config_sha256(a))==64
    assert len(expected_ids(a)) == len(a.workload.prompts)*a.workload.repetitions
    assert sample_id(a,"x",0) != sample_id(a,"x",1)
    assert load_config("configs/m2max-smoke.json").platform_id == "apple-m2-max-64gb"
    assert load_config("configs/m2max-smoke.json").request_model.endswith("Qwen3.6-35B-A3B-MLX-4bit")
    assert a.request_model == "qwen36-35b-a3b-nvfp4"


def test_identity_changes_with_material_config():
    a=load_config("configs/gx10-smoke.yaml")
    b=a.model_copy(deep=True); b.workload.concurrency=2
    assert a.run_id != b.run_id


USER_REQUIRED_FIELDS = {
    "run_id", "timestamp", "system", "model_id", "model_revision", "quantization",
    "runtime", "runtime_revision", "mtp_enabled", "context_tokens", "concurrency", "seed",
    "prompt_tokens", "generated_tokens", "ttft_seconds", "prefill_tokens_per_second",
    "decode_tokens_per_second", "aggregate_tokens_per_second", "peak_memory_gb",
    "average_power_watts", "energy_per_output_token", "mtp_proposed", "mtp_accepted",
    "mtp_acceptance_rate", "quality_task", "quality_score", "correctness_status", "error",
    "full_launch_command",
}


def test_user_contract_is_flat_and_model_schema_fields_match_exactly():
    schema = json.loads(open("schemas/result-v1.schema.json", encoding="utf-8").read())
    model_fields = set(ResultRecord.model_fields)
    schema_fields = set(schema["properties"])
    assert model_fields == schema_fields
    assert USER_REQUIRED_FIELDS <= model_fields
    assert USER_REQUIRED_FIELDS <= set(schema["required"])


def test_cache_state_vocabulary_is_supported():
    config = load_config("configs/gx10-smoke.yaml")
    assert config.workload.cache_state in {"cold_load", "cold_prompt", "warm_prefix"}
