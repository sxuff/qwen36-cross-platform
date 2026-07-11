from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _command(args: list[str]) -> dict[str, Any]:
    if not shutil.which(args[0]):
        return {"available": False, "command": args, "output": None}
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=20, check=False)
        return {"available": True, "command": args, "exit_code": result.returncode,
                "output": result.stdout.strip(), "stderr": result.stderr.strip()}
    except Exception as exc:
        return {"available": True, "command": args, "error": f"{type(exc).__name__}: {exc}"}


def capture_environment() -> dict[str, Any]:
    system = platform.system()
    data: dict[str, Any] = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "adapter": "linux-nvidia" if system == "Linux" else "macos-apple" if system == "Darwin" else "generic",
        "system": {"platform": platform.platform(), "machine": platform.machine(), "python": sys.version},
    }
    if system == "Linux":
        data["os_release"] = _command(["uname", "-a"])
        data["cpu"] = _command(["lscpu", "--json"])
        data["memory"] = _command(["free", "-b"])
        data["nvidia_smi"] = _command(["nvidia-smi", "-q", "-x"])
        data["cuda_compiler"] = _command(["nvcc", "--version"])
    elif system == "Darwin":
        data["sw_vers"] = _command(["sw_vers"])
        data["hardware"] = _command(["system_profiler", "SPHardwareDataType", "SPDisplaysDataType", "-json"])
        data["memory_pressure"] = _command(["memory_pressure"])
        data["metal"] = _command(["system_profiler", "SPDisplaysDataType"])
    return data


def write_environment(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(capture_environment(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
