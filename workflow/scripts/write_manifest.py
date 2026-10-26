"""Closed-world manifest of the files a rule declared.

The manifest lists those paths and no others. A directory walk is not a
substitute: files that happen to sit under results/ are not products.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path

from workflow.jcc.artifact_integrity import verify_sha256s


def _digest(path: Path) -> str:
    sha256 = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def declared_lines(root: Path, paths: list[Path]) -> list[str]:
    lines = []
    seen: set[str] = set()
    for raw in paths:
        if raw.is_absolute() or ".." in raw.parts:
            raise SystemExit(f"manifest path must stay inside the work tree: {raw}")
        relative = raw.as_posix()
        if relative in seen:
            raise SystemExit(f"manifest repeats {relative}")
        seen.add(relative)
        full = root / raw
        if full.is_symlink() or not full.is_file():
            raise SystemExit(f"manifest input is not a regular file: {relative}")
        lines.append(f"{_digest(full)}  {relative}")
    lines.sort()
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    root = args.root
    lines = declared_lines(root, args.paths)
    with tempfile.TemporaryDirectory(prefix="manifest-") as temporary:
        stage = Path(temporary)
        for raw in args.paths:
            destination = stage / raw
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / raw, destination)
        (stage / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
        verify_sha256s(stage)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
