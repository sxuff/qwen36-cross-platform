from qwen36_bench.environment import capture_environment

def test_environment_capture_is_explicit():
    env=capture_environment()
    assert env["adapter"] in {"linux-nvidia","macos-apple","generic"}
    assert "captured_at" in env and "system" in env
    if env["adapter"]=="linux-nvidia": assert "nvidia_smi" in env
