#!/usr/bin/env python3
"""Standalone regression test for Qwen3.6 exploded-expert NVFP4 names."""

import ast
from collections.abc import Callable
from pathlib import Path
from typing import cast

SOURCE = (
    Path(__file__).parent
    / "vllm-source/vllm/model_executor/layers/fused_moe/routed_experts.py"
)

module = ast.parse(SOURCE.read_text())
function = next(
    node
    for node in module.body
    if isinstance(node, ast.FunctionDef)
    and node.name == "_resolve_expert_param_name"
)
namespace: dict[str, object] = {}
exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE), "exec"), namespace)
resolve = cast(
    Callable[[str, set[str]], str], namespace["_resolve_expert_param_name"]
)

parameter_names = {
    "w13_weight_packed",
    "w13_weight_scale",
    "w13_weight_global_scale",
    "w13_input_global_scale",
    "w2_weight_packed",
    "w2_weight_scale",
    "w2_weight_global_scale",
    "w2_input_global_scale",
}

cases = {
    "w2_input_scale": "w2_input_global_scale",
    "w2_weight_scale_2": "w2_weight_global_scale",
    "w2_weight": "w2_weight_packed",
    "w13_input_scale": "w13_input_global_scale",
    "w13_weight_scale_2": "w13_weight_global_scale",
    "w13_weight": "w13_weight_packed",
    "w2_weight_scale": "w2_weight_scale",
}
for checkpoint_name, expected in cases.items():
    actual = resolve(checkpoint_name, parameter_names)
    assert actual == expected, (checkpoint_name, actual, expected)

print(f"PASS: {len(cases)} NVFP4 expert parameter-name mappings")
