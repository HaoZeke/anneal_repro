"""Clone the pinned anneal commit and build lj_cluster_search from it.

The thin water-v7 bundle is not a source. A missing parent is not repaired
from that file. Search rules stay fail-closed until handoff/anneal-repro-inputs
is present; this script only fetches and builds.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path


PIN_URL = "https://github.com/HaoZeke/anneal"
PIN_COMMIT = "3381f5763f54a2eba142ac5d7eeed261bae57b28"


def _run(argv: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    completed = subprocess.run(argv, cwd=cwd, env=env, check=False, text=True)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def _cargo_binary() -> tuple[str, str]:
    candidates = []
    root = Path("/usr/local/rustup/toolchains")
    if root.is_dir():
        candidates.extend(root.glob("*/bin/cargo"))
    found = shutil.which("cargo")
    if found:
        candidates.append(Path(found))
    best: tuple[tuple[int, ...], Path, str] | None = None
    for candidate in candidates:
        if not candidate.is_file():
            continue
        completed = subprocess.run(
            [str(candidate), "--version"],
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            continue
        text = completed.stdout.strip()
        parts = text.split()
        if len(parts) < 2:
            continue
        nums = []
        for piece in parts[1].split("."):
            if not piece.isdigit():
                break
            nums.append(int(piece))
        if len(nums) < 2:
            continue
        version = tuple(nums[:3])
        if version < (1, 88):
            continue
        if best is None or version > best[0]:
            best = (version, candidate, text)
    if best is None:
        print("cargo 1.88 or newer is required to build edition 2024", file=sys.stderr)
        raise SystemExit(2)
    return str(best[1]), best[2]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--dest", type=Path, required=True)
    parser.add_argument("--target-dir", type=Path, required=True)
    parser.add_argument("--stamp", type=Path, required=True)
    parser.add_argument("--patch", type=Path, required=True)
    args = parser.parse_args()
    if args.url != PIN_URL or args.commit != PIN_COMMIT:
        print("anneal source pin does not match the public develop commit", file=sys.stderr)
        return 2
    if "anneal-3381f576.bundle" in args.url or args.dest.name.endswith(".bundle"):
        print("refusing to build anneal from a bundle", file=sys.stderr)
        return 2
    dest = args.dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not (dest / ".git").is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        _run(["git", "clone", "--branch", "develop", args.url, str(dest)])
    _run(["git", "checkout", "--detach", args.commit], cwd=dest)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=dest, text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=dest, text=True).strip()
    if head != args.commit:
        print(f"checkout is {head}, pin is {args.commit}", file=sys.stderr)
        return 2
    if not args.patch.is_file():
        print(f"derived patch is missing: {args.patch}", file=sys.stderr)
        return 2
    # checkout --detach keeps a dirty example. Reset the tracked tree, then
    # apply the derived-token patch. The unpatched example has no derived arm.
    _run(["git", "checkout", "--force", "--detach", args.commit], cwd=dest)
    _run(["git", "apply", "--whitespace=nowarn", str(args.patch.resolve())], cwd=dest)
    env = os.environ.copy()
    cargo, version = _cargo_binary()
    env["PATH"] = str(Path(cargo).parent) + os.pathsep + env.get("PATH", "")
    # edition 2024 needs cargo 1.88 or newer.
    _run(
        [
            cargo,
            "build",
            "--release",
            "--locked",
            "--example",
            "lj_cluster_search",
            "--features",
            "bank-rpc",
            "--manifest-path",
            str(dest / "Cargo.toml"),
            "--target-dir",
            str(args.target_dir),
        ],
        env=env,
    )
    binary = args.target_dir / "release" / "examples" / "lj_cluster_search"
    if not binary.is_file():
        print("lj_cluster_search was not produced", file=sys.stderr)
        return 2
    args.stamp.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(
        [
            f"url={args.url}",
            f"commit={head}",
            f"tree={tree}",
            f"cargo={version}",
            f"example=lj_cluster_search",
            f"features=bank-rpc",
            f"binary_sha256={_sha256(binary)}",
            f"patch_sha256={_sha256(args.patch)}",
            "unpatched_example_sha256=a75cc25553b01adf5c241d11b150eceafdc3036d50772d9656a7063b16c162da",
            "unpatched_example_note=that binary accepts rec and has no derived token; bayes leaves the threshold at 0.05",
            "water_hexamer=not_built",
            "water_hexamer_reason=ira feature needs IRA_LIB_DIR; water cells stay closed until tblite and CREST pins match",
            "search_rules=lj_cell_when_launch_searches",
            "",
        ]
    )
    args.stamp.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
