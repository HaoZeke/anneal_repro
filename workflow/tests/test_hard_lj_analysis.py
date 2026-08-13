import json
from pathlib import Path

import pytest

from workflow.jcc.analyze_hard_lj import (
    EnsembleOutcome,
    paired_posterior,
    trace_ensemble_outcome,
)


def _write_trace(
    path: Path,
    replica: int,
    energies: list[float | None],
    charges: list[int],
    *,
    sharing: bool,
) -> None:
    records = [
        {
            "kind": "manifest_header",
            "campaign": "jcc-test",
            "ensemble": "lj75-shared-0000" if sharing else "lj75-control-0000",
            "sharing": sharing,
        }
    ]
    aggregate = 0
    for index, (energy, charged) in enumerate(zip(energies, charges, strict=True), 1):
        aggregate += charged
        records.append(
            {
                "kind": "slice",
                "replica": replica,
                "sequence": index,
                "aggregate_charged": aggregate,
                "slice": index,
                "slice_energy": energy,
                "slice_charged_work": charged,
            }
        )
    path.write_text("".join(json.dumps(record) + "\n" for record in records))


def test_trace_outcome_uses_paired_slice_boundaries_and_retains_censoring(
    tmp_path: Path,
) -> None:
    traces = []
    for replica in range(4):
        trace = tmp_path / f"replica-{replica}.jsonl"
        energies = [-396.0, -396.5]
        if replica == 2:
            energies[1] = -397.4923
        _write_trace(trace, replica, energies, [5, 5], sharing=True)
        traces.append(trace)

    outcome = trace_ensemble_outcome(traces, reference=-397.492331, tolerance=1e-4)

    assert outcome.hit
    assert outcome.first_encounter_charged == 40
    assert outcome.terminal_charged == 40

    for replica, trace in enumerate(traces):
        _write_trace(trace, replica, [-396.0, -396.5], [5, 5], sharing=False)

    censored = trace_ensemble_outcome(
        traces, reference=-397.492331, tolerance=1e-4
    )

    assert not censored.hit
    assert censored.first_encounter_charged is None
    assert censored.terminal_charged == 40


def test_paired_posterior_keeps_discordant_ensemble_counts() -> None:
    shared = [
        EnsembleOutcome(True, 10, 40),
        EnsembleOutcome(True, 20, 40),
        EnsembleOutcome(False, None, 40),
        EnsembleOutcome(False, None, 40),
    ]
    control = [
        EnsembleOutcome(False, None, 40),
        EnsembleOutcome(True, 30, 40),
        EnsembleOutcome(True, 25, 40),
        EnsembleOutcome(False, None, 40),
    ]

    summary = paired_posterior(shared, control, draws=20_000, seed=7)

    assert summary.counts == {
        "neither": 1,
        "shared_only": 1,
        "control_only": 1,
        "both": 1,
    }
    assert summary.mean_difference == pytest.approx(0.0, abs=0.015)
    assert summary.probability_shared_better == pytest.approx(0.5, abs=0.02)


def test_paired_posterior_rejects_unpaired_campaigns() -> None:
    with pytest.raises(ValueError, match="paired"):
        paired_posterior(
            [EnsembleOutcome(True, 10, 40)],
            [EnsembleOutcome(False, None, 40), EnsembleOutcome(True, 20, 40)],
        )
