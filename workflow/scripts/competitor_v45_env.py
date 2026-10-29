#!/usr/bin/env python3
"""Record the pinned competitor packages next to the machine row.

The hardware document is the same machine record the other seals use, plus
the package pins. Paths are not written.
"""

from __future__ import annotations

import argparse
import importlib.metadata as metadata
import json
from pathlib import Path

from workflow.lj_csm.hardware import machine_record

PINS = (
    ("ase", "3.29.0"),
    ("agox", "3.11.1"),
    ("pyscf", "2.14.0"),
    ("pet-mad", "1.4.4"),
)
CHECKPOINT = "1.0.2"


def _versions() -> dict[str, str]:
    found = {}
    for distribution, pinned in PINS:
        got = metadata.version(distribution)
        if got != pinned:
            raise SystemExit(f"{distribution} {got} is not the pinned {pinned}")
        found[distribution] = got
    found["pet-mad-checkpoint"] = CHECKPOINT
    found["pyscf-xc"] = "PBE"
    found["pyscf-basis"] = "6-31g*"
    found["pyscf-grid-level"] = "3"
    found["water-cell-A"] = "40"
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hardware", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    args = parser.parse_args()
    versions = _versions()
    record = machine_record()
    record["packages"] = versions
    payload = json.dumps(record, indent=2, sort_keys=True) + "\n"
    args.hardware.parent.mkdir(parents=True, exist_ok=True)
    args.hardware.write_text(payload, encoding="utf-8")
    lines = [f"{key}={value}" for key, value in sorted(versions.items())]
    args.environment.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
