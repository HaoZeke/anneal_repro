"""Classify this host against the paper-machine spec in config/config.yaml.

The label is computed from vendor, family, model, stepping, cores, and
memory. A field left null in the spec is not compared. The reason names
every match, every difference, and every undeclared field.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import yaml

SPEC_KEYS = ("vendor", "family", "model", "stepping", "cores", "memory_kib")
SPEC_PATH = Path(__file__).resolve().parents[2] / "config" / "config.yaml"


def load_paper_machine(path: Path | None = None) -> dict:
    document = yaml.safe_load((path or SPEC_PATH).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or not isinstance(document.get("paper_machine"), dict):
        raise SystemExit(f"paper_machine spec is missing from {path or SPEC_PATH}")
    spec = document["paper_machine"]
    missing = [key for key in SPEC_KEYS if key not in spec]
    if missing:
        raise SystemExit(f"paper_machine spec is missing {', '.join(missing)}")
    return spec


def _cpu_blocks() -> list[dict[str, str]]:
    text = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
    blocks = []
    for chunk in text.split("\n\n"):
        info: dict[str, str] = {}
        for line in chunk.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            info[key.strip()] = value.strip()
        if info:
            blocks.append(info)
    if not blocks:
        raise SystemExit("cpuinfo has no processor block")
    return blocks


def _memory_kib() -> int:
    for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1])
    raise SystemExit("MemTotal is missing from meminfo")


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


def host_machine() -> dict[str, object]:
    blocks = _cpu_blocks()
    info = blocks[0]
    cores = {
        (block.get("physical id", "0"), block.get("core id", str(index)))
        for index, block in enumerate(blocks)
        if "core id" in block or "processor" in block
    }
    bogomips = info.get("bogomips", "")
    return {
        "bogomips": float(bogomips) if bogomips else None,
        "cores": len(cores),
        "cpu_model_name": info.get("model name", ""),
        "family": int(info["cpu family"]),
        "hypervisor": _hypervisor_vendor(),
        "memory_kib": _memory_kib(),
        "model": int(info["model"]),
        "stepping": int(info["stepping"]) if "stepping" in info else None,
        "vendor": info.get("vendor_id", ""),
    }


def _same(host_value: object, spec_value: object) -> bool:
    if isinstance(spec_value, int) and not isinstance(spec_value, bool):
        return int(host_value) == spec_value
    return host_value == spec_value


def classify(host: dict[str, object], spec: dict) -> dict[str, object]:
    matched: list[str] = []
    differed: list[str] = []
    undeclared: list[str] = []
    for key in SPEC_KEYS:
        expected = spec[key]
        if expected is None:
            undeclared.append(key)
            continue
        if _same(host[key], expected):
            matched.append(key)
        else:
            differed.append(key)
    label = "not paper machine" if differed else "paper machine"
    parts: list[str] = []
    if matched:
        parts.append("matched " + ", ".join(matched))
    if differed:
        parts.append(
            "differed "
            + "; ".join(
                f"{key} is {host[key]} against spec {spec[key]}" for key in differed
            )
        )
    if undeclared:
        parts.append(
            "; ".join(
                f"{key} is not declared for the paper machine (host {host[key]})"
                for key in undeclared
            )
        )
    return {
        "machine": label,
        "machine_reason": "; ".join(parts),
        "paper_machine": {key: spec[key] for key in SPEC_KEYS},
    }


def machine_record(paper_cpu_model: int | None = None) -> dict[str, object]:
    """Hardware row for a seal. The label comes from the config spec.

    paper_cpu_model is accepted so existing callers keep working. It does
    not override the spec.
    """
    del paper_cpu_model
    host = host_machine()
    spec = load_paper_machine()
    decision = classify(host, spec)
    return {
        "bogomips": host["bogomips"],
        "cores": host["cores"],
        "cpu_family": host["family"],
        "cpu_model": host["model"],
        "cpu_model_name": host["cpu_model_name"],
        "cpu_stepping": host["stepping"],
        "cpu_vendor": host["vendor"],
        "hypervisor": host["hypervisor"],
        "machine_class": decision["machine"],
        "machine_reason": decision["machine_reason"],
        "memory_kib": host["memory_kib"],
        "paper_cpu_model": spec["model"],
        "paper_machine": decision["paper_machine"],
    }


def write_hw(path: Path, paper_cpu_model: int | None = None) -> dict[str, object]:
    record = machine_record(paper_cpu_model)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return record
