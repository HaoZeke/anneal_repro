#!/usr/bin/env python3
"""Write hardware-start.json and hardware-end.json from the run host. No hostname."""

import json
import pathlib
import re
import shutil
import subprocess
import sys


def text(path):
    try:
        return pathlib.Path(path).read_text(errors="replace")
    except OSError:
        return ""


def cmd(args):
    try:
        out = subprocess.run(args, check=False, capture_output=True, text=True)
    except OSError:
        return ""
    return out.stdout.strip()


def cpuinfo():
    blocks = text("/proc/cpuinfo").split("\n\n")
    fields = {}
    for line in blocks[0].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def main():
    dest = pathlib.Path(sys.argv[1])
    phase = sys.argv[2]
    info = cpuinfo()
    mem = ""
    for line in text("/proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            mem = line.split()[1]
            break
    os_release = {}
    for line in text("/etc/os-release").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            os_release[key] = value.strip().strip('"')
    lscpu = cmd(["lscpu"])
    hypervisor = None
    sockets = None
    threads = None
    cores = None
    for line in lscpu.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if key == "Hypervisor vendor":
            hypervisor = value
        elif key == "Socket(s)":
            sockets = int(value)
        elif key == "Thread(s) per core":
            threads = int(value)
        elif key == "Core(s) per socket":
            cores = int(value)
    blas = sorted(pathlib.Path("/usr/lib/x86_64-linux-gnu/openblas-pthread").glob("libopenblasp-*.so"))
    blas_path = str(blas[-1]) if blas else None
    gcc = cmd(["gcc", "--version"]).splitlines()[:1]
    gfortran = cmd(["gfortran", "--version"]).splitlines()[:1]
    rustc = cmd(["rustc", "--version"])
    cargo = cmd(["cargo", "--version"])
    meson = cmd(["meson", "--version"])
    record = {
        "phase": phase,
        "source": "Read on the run host by workflow/scripts/hardware.py from lscpu, /proc/cpuinfo, /proc/meminfo, uname, and /etc/os-release.",
        "cpu": {
            "vendor_model": info.get("model name"),
            "family": int(info["cpu family"]) if info.get("cpu family", "").isdigit() else None,
            "model": int(info["model"]) if info.get("model", "").isdigit() else None,
            "stepping": int(info["stepping"]) if info.get("stepping", "").isdigit() else None,
            "mhz": float(info["cpu MHz"]) if info.get("cpu MHz") else None,
            "sockets": sockets,
            "cores": cores,
            "threads_per_core": threads,
            "cpus_used": [0, 1, 2, 3, 4, 5, 6, 7],
            "hypervisor": hypervisor,
        },
        "memory_kib": int(mem) if mem.isdigit() else None,
        "os": os_release.get("PRETTY_NAME"),
        "kernel": cmd(["uname", "-r"]),
        "compilers": {
            "gcc": gcc[0] if gcc else None,
            "gfortran": gfortran[0] if gfortran else None,
            "rustc": rustc or None,
            "cargo": cargo or None,
            "meson": meson or None,
        },
        "blas": {
            "path": blas_path,
            "threads": 1,
        },
        "perf": shutil.which("perf"),
        "time_binary": shutil.which("time") if shutil.which("time") and pathlib.Path("/usr/bin/time").is_file() else None,
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
