#!/usr/bin/env python3
"""Stage the paired-complete part of a running hard-LJ campaign.

The analyzer requires every ensemble it discovers to carry a TERMINAL_OK
marker, which is right for a finished campaign and useless while one is
still running: a single unfinished ensemble stops the whole analysis. A
campaign that runs its arms as two throttled arrays also finishes them at
slightly different times, so at any moment some indices are complete in
one arm alone. Those indices cannot enter a paired comparison.

This builds a directory of symbolic links holding only the indices that
are complete in both arms, which the analyzer then reads as an ordinary
campaign root. Nothing is copied and nothing under the campaign is
written, so staging a running campaign cannot disturb it.

Usage: stage_complete_pairs.py CAMPAIGN_ROOT SYSTEM STAGING_ROOT
"""

from __future__ import annotations

import sys
from pathlib import Path

ARMS = ("shared", "control")


def complete_indices(root: Path, system: str, arm: str) -> dict[str, Path]:
    """Ensembles of one arm that have declared themselves terminal."""
    arm_root = root / system / arm
    if not arm_root.is_dir():
        return {}
    found: dict[str, Path] = {}
    for ensemble in sorted(arm_root.glob(f"{system}-{arm}-*")):
        if (ensemble / "TERMINAL_OK").is_file():
            found[ensemble.name.rsplit("-", 1)[-1]] = ensemble
    return found


def stage(root: Path, system: str, staging: Path) -> list[str]:
    """Link every index complete in both arms and return those indices."""
    per_arm = {arm: complete_indices(root, system, arm) for arm in ARMS}
    paired = sorted(set(per_arm["shared"]) & set(per_arm["control"]))
    for arm in ARMS:
        target = staging / system / arm
        target.mkdir(parents=True, exist_ok=True)
        for index in paired:
            source = per_arm[arm][index]
            link = target / source.name
            if link.is_symlink() or link.exists():
                link.unlink()
            link.symlink_to(source)
    return paired


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    root, system, staging = Path(argv[1]), argv[2], Path(argv[3])
    per_arm = {arm: complete_indices(root, system, arm) for arm in ARMS}
    paired = stage(root, system, staging)
    for arm in ARMS:
        unpaired = sorted(set(per_arm[arm]) - set(paired))
        if unpaired:
            print(
                f"{arm}: {len(unpaired)} complete without a partner "
                f"({', '.join(unpaired)})",
                file=sys.stderr,
            )
    if not paired:
        print("no index is complete in both arms yet", file=sys.stderr)
        return 1
    print(f"staged {len(paired)} paired ensembles: {', '.join(paired)}")
    print(staging)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
