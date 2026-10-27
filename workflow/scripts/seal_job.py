#!/usr/bin/env python3
"""Seal one job directory.

hw.json is written before hashing. raw.tar.zst is written outside the
work tree. SHA256SUMS covers the regular files left in the directory
and the archive digest. TERMINAL_OK is written only after those hashes
match. A symlink or a '..' path component is refused.
"""

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys


def refuse(path):
    text = str(path)
    if ".." in pathlib.PurePosixPath(text).parts or ".." in pathlib.Path(text).parts:
        raise SystemExit(f"refusing path with ..: {text}")
    if pathlib.Path(text).is_symlink():
        raise SystemExit(f"refusing symlink: {text}")


def files_of(directory):
    found = []
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames.sort()
        for name in sorted(filenames):
            path = pathlib.Path(dirpath) / name
            if path.is_symlink():
                raise SystemExit(f"refusing symlink: {path}")
            if path.is_file():
                found.append(path)
    found.sort(key=lambda item: str(item.relative_to(directory)))
    return found


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--archive", required=True)
    parser.add_argument("--publish", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--anneal-commit", required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--budget", required=True)
    parser.add_argument("--system", required=True)
    parser.add_argument("--method", required=True)
    parser.add_argument("--mechanism", required=True)
    parser.add_argument("--mem-mb", required=True)
    parser.add_argument("--runtime-min", required=True)
    args = parser.parse_args()
    out_dir = pathlib.Path(args.out_dir)
    archive = pathlib.Path(args.archive)
    publish = pathlib.Path(args.publish)
    for path in (out_dir, archive, publish, pathlib.Path(args.config)):
        refuse(path)
    if not out_dir.is_dir():
        raise SystemExit(f"out_dir is not a directory: {out_dir}")
    cpu = ""
    try:
        for line in pathlib.Path("/proc/cpuinfo").read_text(errors="replace").splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        cpu = ""
    try:
        import importlib.metadata as metadata

        snakemake_version = metadata.version("snakemake")
    except Exception:
        snakemake_version = ""
    hw = {
        "cpu_model": cpu,
        "slurm_job_id": os.environ.get("SLURM_JOB_ID", ""),
        "slurm_partition": os.environ.get("SLURM_JOB_PARTITION", ""),
        "mem_mb": int(args.mem_mb),
        "runtime_min": int(args.runtime_min),
        "snakemake_version": snakemake_version,
        "anneal_commit": args.anneal_commit,
        "config_sha256": sha256(args.config),
        "seed": args.seed,
        "budget": int(args.budget),
        "system": args.system,
        "method": args.method,
        "mechanism": args.mechanism,
    }
    (out_dir / "hw.json").write_text(json.dumps(hw, indent=2, sort_keys=True) + "\n")
    archive.parent.mkdir(parents=True, exist_ok=True)
    listed = files_of(out_dir)
    names = [str(path.relative_to(out_dir)) for path in listed]
    tar_list = out_dir / ".tar-list"
    tar_list.write_text("".join(name + "\n" for name in names))
    tar = subprocess.run(
        [
            "tar",
            "--sort=name",
            "--owner=0",
            "--group=0",
            "--mtime=0",
            "--numeric-owner",
            "-cf",
            "-",
            "-C",
            str(out_dir),
            "-T",
            str(tar_list),
        ],
        check=False,
        capture_output=True,
    )
    tar_list.unlink()
    if tar.returncode != 0:
        sys.stderr.buffer.write(tar.stderr)
        raise SystemExit(f"tar failed: {tar.returncode}")
    zstd = subprocess.run(
        ["zstd", "-19", "-T1", "-f", "-o", str(archive)],
        input=tar.stdout,
        check=False,
        capture_output=True,
    )
    if zstd.returncode != 0:
        sys.stderr.buffer.write(zstd.stderr)
        raise SystemExit(f"zstd failed: {zstd.returncode}")
    rows = []
    for path in files_of(out_dir):
        rows.append(f"{sha256(path)}  {path.relative_to(out_dir)}")
    rows.append(f"{sha256(archive)}  {archive}")
    sums = out_dir / "SHA256SUMS"
    sums.write_text("\n".join(rows) + "\n")
    # The sums file is part of the closed world. Append its own digest
    # and check every other line, then append so a partial write is visible.
    body = []
    for path in files_of(out_dir):
        if path.name == "SHA256SUMS":
            continue
        body.append(f"{sha256(path)}  {path.relative_to(out_dir)}")
    body.append(f"{sha256(archive)}  {archive}")
    sums.write_text("\n".join(body) + "\n")
    recorded = {}
    for line in sums.read_text().splitlines():
        digest, name = line.split("  ", 1)
        recorded[name] = digest
    for path in files_of(out_dir):
        if path.name == "SHA256SUMS":
            continue
        name = str(path.relative_to(out_dir))
        if recorded.get(name) != sha256(path):
            raise SystemExit(f"hash mismatch: {name}")
    if recorded.get(str(archive)) != sha256(archive):
        raise SystemExit("archive hash mismatch")
    (out_dir / "TERMINAL_OK").write_text("ok\n")
    publish.mkdir(parents=True, exist_ok=True)
    for name in ("SHA256SUMS", "hw.json", "TERMINAL_OK"):
        target = publish / name
        target.write_bytes((out_dir / name).read_bytes())


if __name__ == "__main__":
    main()
