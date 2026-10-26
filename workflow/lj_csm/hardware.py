"""Per-seed hardware record. Model 173 is the paper machine."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

PAPER_CPU_MODEL = 173


def _cpuinfo() -> dict[str, str]:
    text = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
    block = text.split("\n\n", 1)[0]
    info: dict[str, str] = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        info[key.strip()] = value.strip()
    return info


def _hypervisor_vendor() -> str:
    result = subprocess.run(
        ["lscpu"],
        check=True,
        capture_output=True,
        text=True,
    )
    for line in result.stdout.splitlines():
        if line.startswith("Hypervisor vendor:"):
            return line.split(":", 1)[1].strip()
    return ""


def machine_record(paper_cpu_model: int = PAPER_CPU_MODEL) -> dict[str, object]:
    info = _cpuinfo()
    model = int(info["model"])
    machine_class = (
        "paper machine" if model == paper_cpu_model else "not paper machine"
    )
    bogomips = info.get("bogomips", "")
    return {
        "bogomips": float(bogomips) if bogomips else None,
        "cpu_family": int(info["cpu family"]),
        "cpu_model": model,
        "cpu_model_name": info.get("model name", ""),
        "cpu_stepping": int(info["stepping"]) if "stepping" in info else None,
        "cpu_vendor": info.get("vendor_id", ""),
        "hypervisor": _hypervisor_vendor(),
        "machine_class": machine_class,
        "paper_cpu_model": paper_cpu_model,
    }


def write_hw(path: Path, paper_cpu_model: int = PAPER_CPU_MODEL) -> dict[str, object]:
    record = machine_record(paper_cpu_model)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return record
