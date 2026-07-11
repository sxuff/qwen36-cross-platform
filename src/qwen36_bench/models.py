from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Endpoint(StrictModel):
    base_url: str
    api_key_env: str = "OPENAI_API_KEY"
    timeout_seconds: float = Field(300, gt=0)


class Generation(StrictModel):
    max_tokens: int = Field(256, gt=0)
    temperature: float = Field(0, ge=0)
    top_p: float = Field(1, gt=0, le=1)
    seed: int | None = 0
    extra_body: dict[str, Any] = Field(default_factory=dict)


class Workload(StrictModel):
    prompts: list[str] = Field(min_length=1)
    concurrency: int = Field(1, gt=0)
    repetitions: int = Field(1, gt=0)
    warmup_repetitions: int = Field(0, ge=0)
    cache_state: Literal["cold_load", "cold_prompt", "warm_prefix"] = "cold_prompt"


class RunConfig(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    name: str
    model: str
    # Runtime-facing handle. This may be a local path while `model` remains
    # the canonical lineage ID recorded in results.
    served_model: str | None = None
    model_revision: str
    platform_id: str
    quantization: str | None = None
    runtime: str
    runtime_revision: str | None = None
    mtp_enabled: bool | None = None
    context_tokens: int | None = Field(None, gt=0)
    full_launch_command: str | None = None
    kv_cache_enabled: bool | None = None
    endpoint: Endpoint
    generation: Generation = Field(default_factory=Generation)
    workload: Workload
    tags: dict[str, str] = Field(default_factory=dict)

    @property
    def request_model(self) -> str:
        return self.served_model or self.model

    def canonical_identity(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @property
    def run_id(self) -> str:
        canonical = json.dumps(self.canonical_identity(), sort_keys=True, separators=(",", ":"))
        return f"run-{sha256(canonical.encode()).hexdigest()[:20]}"


class Timing(StrictModel):
    request_start_ns: int
    first_token_ns: int | None
    response_end_ns: int
    ttft_ms: float | None
    # True server-side prefill only. Never derived from client TTFT.
    prompt_ms: float | None
    decode_ms: float | None
    end_to_end_ms: float


class Usage(StrictModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    prompt_tokens_per_second: float | None = None
    decode_tokens_per_second: float | None = None
    aggregate_tokens_per_second: float | None = None


class ResultRecord(StrictModel):
    """Canonical v1 JSONL/Parquet row. All contract metrics are flat and nullable."""

    # User-required flat contract.
    run_id: str
    timestamp: str
    system: str
    model_id: str
    model_revision: str
    quantization: str | None
    runtime: str
    runtime_revision: str | None
    mtp_enabled: bool | None
    context_tokens: int | None
    concurrency: int = Field(gt=0)
    seed: int | None
    prompt_tokens: int | None
    generated_tokens: int | None
    ttft_seconds: float | None
    prefill_tokens_per_second: float | None
    decode_tokens_per_second: float | None
    aggregate_tokens_per_second: float | None
    peak_memory_gb: float | None
    average_power_watts: float | None
    energy_per_output_token: float | None
    mtp_proposed: int | None
    mtp_accepted: int | None
    mtp_acceptance_rate: float | None
    quality_task: str | None
    quality_score: float | None
    correctness_status: Literal["pass", "fail", "not_evaluated", "error"]
    error: str | None
    full_launch_command: str | None

    # Classification and additional telemetry requested by the review.
    cache_state: Literal["cold_load", "cold_prompt", "warm_prefix"]
    metric_scope: Literal["per_request"] = "per_request"
    per_request_ttft_seconds: float | None
    per_request_decode_tokens_per_second: float | None
    per_request_end_to_end_seconds: float
    output_corrupted: bool
    retry_count: int = Field(ge=0)
    retry_reason: str | None
    kv_cache_enabled: bool | None
    average_accepted_draft_length: float | None

    # Existing audit/reproduction fields retained.
    schema_version: Literal["1.0"] = "1.0"
    sample_id: str
    sequence: int = Field(ge=0)
    status: Literal["complete", "error"]
    started_at: str
    completed_at: str
    config_sha256: str
    platform_id: str
    model: str
    task_category: Literal["coding", "tools", "retrieval", "puzzle", "performance"] = "performance"
    prompt_sha256: str
    prompt_text: str
    raw_response: dict[str, Any] | None
    output_text: str
    finish_reason: str | None
    timing: Timing
    usage: Usage
    repetition: int
    error_type: str | None = None
    error_message: str | None = None
    environment_path: str
    tags: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def coherent_status(self):
        if self.status == "complete" and (self.error_type or self.error):
            raise ValueError("complete records cannot contain an error")
        if self.status == "error" and not (self.error_type and self.error):
            raise ValueError("error records require error_type and error")
        if self.mtp_proposed and self.mtp_accepted is not None:
            expected = self.mtp_accepted / self.mtp_proposed
            if self.mtp_acceptance_rate is not None and abs(self.mtp_acceptance_rate - expected) > 1e-9:
                raise ValueError("mtp_acceptance_rate is inconsistent with counts")
        return self


def load_config(path: str | Path) -> RunConfig:
    path = Path(path)
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) if path.suffix.lower() in {".yaml", ".yml"} else json.load(fh)
    return RunConfig.model_validate(data)


def config_sha256(config: RunConfig) -> str:
    raw = json.dumps(config.canonical_identity(), sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode()).hexdigest()
