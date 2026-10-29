#!/usr/bin/env bash
# Install the pinned landfold CLI into the active Pixi/conda prefix.
# Pins (version, rev, source_sha256) live in repro.yaml.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
repro="${root}/repro.yaml"
python3 - "$repro" <<'PY'
import hashlib, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import yaml

repro = Path(sys.argv[1])
doc = yaml.safe_load(repro.read_text())
pin = doc["landfold"]
version = pin["version"]
rev = pin["rev"]
want = pin["source_sha256"]
url = f"https://github.com/lode-org/landfold/archive/{rev}.tar.gz"
prefix = Path(os.environ.get("CONDA_PREFIX") or os.environ.get("PIXI_ENVIRONMENT_PATH") or "")
if not prefix.is_dir():
    raise SystemExit("CONDA_PREFIX or PIXI_ENVIRONMENT_PATH must point at the Pixi env")
bindir = prefix / "bin"
bindir.mkdir(parents=True, exist_ok=True)


def collapse_inline_tables(text: str) -> str:
    """Cargo rejects multiline inline tables; fold them to one line."""

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        body = ", ".join(
            line.strip().rstrip(",")
            for line in match.group(2).splitlines()
            if line.strip()
        )
        return f"{name} = {{ {body} }}"

    return re.sub(
        r"^([A-Za-z0-9_-]+) = \{\n(.*?)^\}$",
        repl,
        text,
        flags=re.M | re.S,
    )


with tempfile.TemporaryDirectory(prefix="landfold-src-") as tmp:
    tmp_path = Path(tmp)
    archive = tmp_path / "landfold.tar.gz"
    subprocess.run(["curl", "-fsSL", url, "-o", str(archive)], check=True)
    got = hashlib.sha256(archive.read_bytes()).hexdigest()
    if got != want:
        raise SystemExit(f"landfold source sha256 {got} != pin {want}")
    subprocess.run(["tar", "-xzf", str(archive), "-C", str(tmp_path)], check=True)
    srcs = [p for p in tmp_path.iterdir() if p.is_dir() and p.name.startswith("landfold")]
    if len(srcs) != 1:
        raise SystemExit(f"expected one landfold source dir, got {srcs}")
    src = srcs[0]
    cargo_toml = src / "Cargo.toml"
    text = cargo_toml.read_text()
    if f'version = "{version}"' not in text:
        raise SystemExit(f"Cargo.toml does not declare version {version}")
    cargo_toml.write_text(collapse_inline_tables(text))
    target = tmp_path / "target"
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(target)
    subprocess.run(
        ["cargo", "build", "--release", "--manifest-path", str(src / "Cargo.toml")],
        check=True,
        env=env,
    )
    built = target / "release" / "landfold"
    if not built.is_file():
        raise SystemExit(f"cargo did not write {built}")
    dest = bindir / "landfold"
    shutil.copy2(built, dest)
    dest.chmod(0o755)

report = subprocess.run([str(dest), "--version"], check=True, capture_output=True, text=True)
print(report.stdout.strip() or report.stderr.strip())
print(f"installed {dest}")
PY
