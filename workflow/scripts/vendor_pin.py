"""Write the vendored anneal commit so shard jobs depend on it."""

from __future__ import annotations

import argparse
from pathlib import Path


def commit_from_gitrepo(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("commit ="):
            commit = line.split("=", 1)[1].strip()
            if len(commit) != 40:
                raise SystemExit(f"vendored commit is not 40 hex characters: {commit}")
            return commit
    raise SystemExit("anneal/.gitrepo has no commit pin")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("gitrepo", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    commit = commit_from_gitrepo(args.gitrepo.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(commit + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
