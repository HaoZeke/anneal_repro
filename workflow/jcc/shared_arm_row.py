#!/usr/bin/env python3
"""The cooperative arm's absolute record, in published-table form.

The paired analyzer answers what sharing contributes over the same
chains without it. This answers the question the published record is
written in: how many ensembles found the reference, and at how many
counted force evaluations. One row, suitable next to Wales--Doye, GMIN,
and minima hopping, whose budgets the caption already marks as not
commensurate.

Usage: shared_arm_row.py CAMPAIGN_ROOT SYSTEM [--tolerance T]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workflow.jcc.analyze_hard_lj import (  # noqa: E402
    REFERENCES,
    _completed_ensemble,
    trace_ensemble_outcome,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign_root", type=Path)
    parser.add_argument("system", choices=sorted(REFERENCES))
    parser.add_argument("--tolerance", type=float, default=1e-4)
    arguments = parser.parse_args(argv)

    arm_root = arguments.campaign_root / arguments.system / "shared"
    outcomes = []
    for ensemble in sorted(arm_root.glob(f"{arguments.system}-shared-*")):
        if not (ensemble / "TERMINAL_OK").is_file():
            print(f"skipping unsealed {ensemble.name}", file=sys.stderr)
            continue
        completed = _completed_ensemble(
            ensemble, system=arguments.system, arm="shared"
        )
        outcomes.append(
            (
                ensemble.name,
                trace_ensemble_outcome(
                    completed.paths,
                    reference=REFERENCES[arguments.system],
                    tolerance=arguments.tolerance,
                    terminal_budget=completed.aggregate_budget,
                    expected_sharing=True,
                    expected_ensemble=ensemble.name,
                ),
            )
        )
    if not outcomes:
        print("no sealed shared ensembles", file=sys.stderr)
        return 1

    hits = [(name, o) for name, o in outcomes if o.hit]
    firsts = sorted(
        o.first_encounter_charged
        for _, o in hits
        if o.first_encounter_charged is not None
    )
    print(f"system: {arguments.system}")
    print(f"sealed shared ensembles: {len(outcomes)}")
    print(f"reference hits: {len(hits)} of {len(outcomes)}")
    for name, o in outcomes:
        first = o.first_encounter_charged
        print(
            f"  {name}: hit={o.hit}  terminal {o.terminal_charged}"
            + (f"  first at {first}" if first is not None else "")
        )
    if firsts:
        median = firsts[len(firsts) // 2]
        print(f"median first encounter among hits: {median}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
