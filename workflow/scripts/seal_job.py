"""Fail-closed seal for one scientific job.

The small directory is what later rules and git see. The raw directory is
packed into a deterministic zstd archive outside that directory. SHA256SUMS
is closed-world: artifact_integrity rejects symlinks, "..", duplicates,
missing files, and unlisted files. TERMINAL_OK is written only after that
check passes.

Snakemake writes benchmark records after the shell returns, so the benchmark
file stays beside the sealed directory. Putting it inside would make the
closed-world hash stale as soon as the job succeeded.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

from workflow.jcc.artifact_integrity import ArtifactIntegrityError, verify_sha256s
from workflow.jcc.finalize_production import TERMINAL_PAYLOAD
from workflow.lj_csm.hardware import machine_record


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def refuse_unsafe(root: Path) -> None:
    """Reject symlink escapes and parent-directory components."""
    if ".." in root.parts:
        raise SystemExit(f"refusing path with '..': {root}")
    if root.is_symlink():
        raise SystemExit(f"refusing symlink: {root}")
    if not root.exists():
        return
    for path in root.rglob("*"):
        if ".." in path.relative_to(root).parts:
            raise SystemExit(f"refusing path with '..': {path}")
        if path.is_symlink():
            raise SystemExit(f"refusing symlink: {path}")


def _cpuinfo_lines() -> list[str]:
    try:
        text = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return text.splitlines()


def cpu_model() -> str:
    """First unique model name. This is not a nodename."""
    seen: list[str] = []
    for line in _cpuinfo_lines():
        if not line.lower().startswith("model name"):
            continue
        value = line.split(":", 1)[1].strip()
        if value and value not in seen:
            seen.append(value)
    return seen[0] if seen else "unknown"


def cpu_model_id() -> str:
    """Numeric model field. A generic model name is not the paper machine."""
    for line in _cpuinfo_lines():
        key, _, value = line.partition(":")
        if key.strip().lower() == "model":
            return value.strip() or "unknown"
    return "unknown"


def snakemake_version() -> str:
    try:
        return importlib.metadata.version("snakemake")
    except importlib.metadata.PackageNotFoundError:
        return "unavailable"


def deterministic_tar(src: Path) -> bytes:
    buffer = io.BytesIO()
    files = sorted(
        (
            path
            for path in src.rglob("*")
            if path.is_file() and not path.is_symlink()
        ),
        key=lambda path: path.relative_to(src).as_posix(),
    )
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.GNU_FORMAT) as archive:
        for path in files:
            relative = path.relative_to(src).as_posix()
            info = archive.gettarinfo(str(path), arcname=relative)
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mtime = 0
            info.mode = 0o644
            with path.open("rb") as handle:
                archive.addfile(info, handle)
    return buffer.getvalue()


def zstd_compress(payload: bytes) -> bytes:
    """zstd -19 -T1. One thread, so the frame does not depend on a core count."""
    binary = shutil.which("zstd")
    if binary is None:
        raise SystemExit("zstd is required to seal a raw archive")
    result = subprocess.run(
        [binary, "-19", "-T1", "-c"],
        input=payload,
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise SystemExit(f"zstd failed: {message}")
    return result.stdout


def write_hw(path: Path, fields: dict) -> None:
    path.write_text(
        json.dumps(fields, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _checksum_lines(small_dir: Path) -> list[str]:
    records = []
    for path in sorted(small_dir.rglob("*"), key=lambda item: item.as_posix()):
        if not path.is_file() or path.is_symlink():
            continue
        relative = PurePosixPath(path.relative_to(small_dir).as_posix())
        if relative.name in {"SHA256SUMS", "TERMINAL_OK"}:
            continue
        records.append(f"{_sha256_file(path)}  {relative.as_posix()}\n")
    records.append(f"{_sha256_bytes(TERMINAL_PAYLOAD)}  TERMINAL_OK\n")
    records.sort()
    return records


def seal(
    small_dir: Path,
    raw_dir: Path | None,
    archive: Path | None,
    fields: dict,
) -> None:
    small_dir.mkdir(parents=True, exist_ok=True)
    refuse_unsafe(small_dir)
    terminal = small_dir / "TERMINAL_OK"
    manifest = small_dir / "SHA256SUMS"
    if terminal.is_symlink() or terminal.exists():
        terminal.unlink()
    if manifest.is_symlink() or manifest.exists():
        manifest.unlink()
    if raw_dir is not None:
        refuse_unsafe(raw_dir)
        if not raw_dir.is_dir():
            raise SystemExit(f"raw directory is missing: {raw_dir}")
        if archive is None:
            raise SystemExit("an archive path is required when a raw directory is set")
        if ".." in archive.parts:
            raise SystemExit(f"refusing archive path with '..': {archive}")
        archive.parent.mkdir(parents=True, exist_ok=True)
        packed = zstd_compress(deterministic_tar(raw_dir))
        archive.write_bytes(packed)
        (small_dir / "archive.sha256").write_text(
            _sha256_bytes(packed) + "  " + archive.name + "\n",
            encoding="utf-8",
        )
    else:
        (small_dir / "archive.sha256").write_text(
            "no-raw-archive\n",
            encoding="utf-8",
        )
    write_hw(small_dir / "hw.json", fields)
    manifest.write_text("".join(_checksum_lines(small_dir)), encoding="utf-8")
    terminal.write_bytes(TERMINAL_PAYLOAD)
    try:
        verify_sha256s(small_dir)
    except ArtifactIntegrityError as error:
        terminal.unlink(missing_ok=True)
        raise SystemExit(f"seal verification failed: {error}") from error


def job_fields(
    *,
    anneal_commit: str,
    config_path: Path,
    seed: int,
    budget: int,
    system: str,
    method: str,
    mechanism: str,
    mem_mb: int,
    runtime_min: int,
) -> dict:
    if not config_path.is_file():
        raise SystemExit(f"config file is missing: {config_path}")
    hardware = machine_record()
    return {
        "anneal_commit": anneal_commit,
        "budget": budget,
        "config_sha256": _sha256_file(config_path),
        "cpu_cores": hardware["cores"],
        "cpu_family": hardware["cpu_family"],
        "cpu_model": cpu_model(),
        "cpu_model_id": cpu_model_id(),
        "cpu_stepping": hardware["cpu_stepping"],
        "cpu_vendor": hardware["cpu_vendor"],
        "machine": hardware["machine_class"],
        "machine_reason": hardware["machine_reason"],
        "mem_mb": mem_mb,
        "memory_kib": hardware["memory_kib"],
        "mechanism": mechanism,
        "method": method,
        "paper_machine": hardware["paper_machine"],
        "runtime_min": runtime_min,
        "seed": seed,
        "slurm_job_id": os.environ.get("SLURM_JOB_ID", ""),
        "slurm_partition": os.environ.get("SLURM_JOB_PARTITION", ""),
        "snakemake_version": snakemake_version(),
        "system": system,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--small-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--mem-mb", type=int, required=True)
    parser.add_argument("--runtime-min", type=int, required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--system", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--mechanism", default="")
    args = parser.parse_args()
    fields = job_fields(
        anneal_commit=args.anneal_commit,
        config_path=args.config,
        seed=args.seed,
        budget=args.budget,
        system=args.system,
        method=args.method,
        mechanism=args.mechanism,
        mem_mb=args.mem_mb,
        runtime_min=args.runtime_min,
    )
    seal(args.small_dir, args.raw_dir, args.archive, fields)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
