"""Write deterministic source, environment, and campaign provenance."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import os
import subprocess
import sys
from pathlib import Path


IGNORED_PARTS = {
    ".bench",
    ".git",
    ".pixi",
    ".snakemake",
    ".ruff_cache",
    "__pycache__",
    "dist",
    "results",
    "target",
}
SOURCE_ROOTS = (
    Path("anneal/src"),
    Path("anneal/python"),
    Path("anneal/proofs"),
    Path("anneal/experiments"),
    Path("anneal/tests"),
    Path("workflow"),
)
PINNED_FILES = (
    Path("pixi.toml"),
    Path("pixi.lock"),
    Path("anneal/Cargo.toml"),
    Path("anneal/Cargo.lock"),
    Path("anneal/.gitrepo"),
    Path("config/toms_cutest_manifest.csv"),
    Path("config/toms_cutest_census.csv"),
    Path("config/benchmarks.yaml"),
    Path("workflow/schemas/config.schema.yaml"),
    Path("results_jcc/calibration/SHA256SUMS"),
)
PACKAGES = (
    "anneal",
    "botorch",
    "cma",
    "nevergrad",
    "numpy",
    "py-bobyqa",
    "pycutest",
    "scipy",
    "snakemake",
    "sympy",
)


def _included(path: Path) -> bool:
    return not any(part in IGNORED_PARTS for part in path.parts)


def source_tree_digest(root: Path, source_roots) -> tuple[str, int]:
    """Hash relative paths and contents for a deterministic source snapshot."""
    files = set()
    for relative in source_roots:
        candidate = root / relative
        if candidate.is_file() and _included(relative):
            files.add(relative)
        elif candidate.is_dir():
            files.update(
                path.relative_to(root)
                for path in candidate.rglob("*")
                if path.is_file() and _included(path.relative_to(root))
            )
    digest = hashlib.sha256()
    for relative in sorted(files, key=lambda path: path.as_posix()):
        digest.update(relative.as_posix().encode())
        digest.update(b"\0")
        digest.update((root / relative).read_bytes())
        digest.update(b"\0")
    return digest.hexdigest(), len(files)


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command_version(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        return f"unavailable:{type(exc).__name__}"
    output = result.stdout.strip() or result.stderr.strip()
    return output.splitlines()[0] if output else "unknown"


def package_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "unavailable"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--extra", type=Path, nargs="*", default=[])
    args = parser.parse_args()
    root = args.root.resolve()
    config = args.config if args.config.is_absolute() else root / args.config
    source_digest, source_files = source_tree_digest(root, SOURCE_ROOTS)
    uname = os.uname()

    lines = [
        "anneal-repro-provenance-v2",
        f"kernel={uname.release}",
        f"machine={uname.machine}",
        f"python={sys.version.splitlines()[0]}",
        f"rustc={command_version(['rustc', '--version'])}",
        f"cargo={command_version(['cargo', '--version'])}",
        f"java={command_version(['java', '-version'])}",
        f"source_tree_files={source_files}",
        f"source_tree_sha256={source_digest}",
        f"campaign_config={config.relative_to(root).as_posix()}",
        f"campaign_config_sha256={file_digest(config)}",
    ]
    for relative in PINNED_FILES:
        path = root / relative
        value = file_digest(path) if path.is_file() else "missing"
        lines.append(f"file_sha256[{relative.as_posix()}]={value}")
    for package in PACKAGES:
        lines.append(f"package[{package}]={package_version(package)}")
    for extra in args.extra:
        path = extra if extra.is_absolute() else root / extra
        if not path.is_file():
            raise SystemExit(f"provenance input is missing: {extra}")
        relative = path.resolve().relative_to(root)
        if ".." in relative.parts:
            raise SystemExit(f"provenance input escapes the work tree: {extra}")
        lines.append(f"file_sha256[{relative.as_posix()}]={file_digest(path)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
