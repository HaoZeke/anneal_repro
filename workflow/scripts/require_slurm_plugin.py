"""Refuse a Slurm profile unless plugin 2.8 or newer is the installed one."""

from __future__ import annotations

import sys
from importlib.metadata import PackageNotFoundError, version


MESSAGE = (
    "Slurm profiles need the cluster Pixi environment "
    "(snakemake-executor-plugin-slurm>=2.8). "
    "The default environment does not provide that plugin. "
    "Run: pixi run -e cluster -- snakemake --profile profiles/elja"
)


def plugin_version() -> str | None:
    try:
        return version("snakemake-executor-plugin-slurm")
    except PackageNotFoundError:
        return None


def version_ok(value: str | None) -> bool:
    if value is None:
        return False
    parts = []
    for piece in value.split(".")[:2]:
        if not piece.isdigit():
            return False
        parts.append(int(piece))
    if len(parts) < 2:
        return False
    return tuple(parts) >= (2, 8)


def require_slurm_plugin() -> None:
    found = plugin_version()
    if not version_ok(found):
        print(MESSAGE, file=sys.stderr)
        raise SystemExit(2)
