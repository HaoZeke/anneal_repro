"""Build lj_board from the vendored tree pinned by anneal/.gitrepo.

The thin water-v7 bundle is not a source. A missing parent is not repaired
from that file.
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from workflow.scripts.vendor_pin import commit_from_gitrepo


PIN_URL = "https://github.com/HaoZeke/anneal"


def _run(argv: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    completed = subprocess.run(argv, cwd=cwd, env=env, check=False, text=True)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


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
    pin = commit_from_gitrepo(Path("anneal/.gitrepo").read_text(encoding="utf-8"))
    if args.url != PIN_URL or args.commit != pin:
        print("anneal source pin does not match anneal/.gitrepo", file=sys.stderr)
        return 2
    if "anneal-3381f576.bundle" in args.url or args.dest.name.endswith(".bundle"):
        print("refusing to build anneal from a bundle", file=sys.stderr)
        return 2
    root = Path(__file__).resolve().parents[2]
    binary = args.target_dir / "lj_board"
    _run(["bash", str(root / "workflow" / "lj_csm" / "build_lj_board.sh"), str(binary)])
    if not binary.is_file():
        print("lj_board was not produced", file=sys.stderr)
        return 2
    args.stamp.parent.mkdir(parents=True, exist_ok=True)
    args.stamp.write_text(
        "\n".join(
            [
                f"url={args.url}",
                f"commit={pin}",
                "pin_source=anneal/.gitrepo",
                f"binary=lj_board",
                f"binary_sha256={_sha256(binary)}",
                "water_hexamer=not_built",
                "",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
