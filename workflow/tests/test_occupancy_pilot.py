"""Coordinator ledger work must divide across the replica wave."""

from pathlib import Path

from workflow.scripts.occupancy_pilot import ledger_budget, pin_qcg_client, slurm_task_slots


def test_paper_four_million_is_not_a_multiple_of_48():
    assert 4_000_000 % 48 != 0


def test_ledger_budget_is_the_largest_multiple_at_or_below_the_paper_target():
    assert ledger_budget(4_000_000, 48) == 3_999_984
    assert ledger_budget(400_000, 48) == 399_984
    assert ledger_budget(4_000_000, 48) % 48 == 0
    assert ledger_budget(4_000_000, 48) // 48 == 83_333


def test_already_divisible_budget_is_unchanged():
    assert ledger_budget(48, 48) == 48


def test_paper_budget_per_replica_times_wave_divides():
    assert ledger_budget(4_000_000 * 48, 48) == 4_000_000 * 48
    assert ledger_budget(4_000_000 * 48, 48) // 48 == 4_000_000
    assert ledger_budget(400_000 * 48, 48) // 48 == 400_000


def test_slurm_jobstep_one_task_still_reads_node_cpus(monkeypatch):
    monkeypatch.setenv("SLURM_NTASKS", "1")
    monkeypatch.setenv("SLURM_JOB_CPUS_PER_NODE", "48")
    assert slurm_task_slots() == 48


def test_hyperthread_node_count_is_halved(monkeypatch):
    monkeypatch.delenv("SLURM_NTASKS", raising=False)
    monkeypatch.setenv("SLURM_CPUS_ON_NODE", "96")
    assert slurm_task_slots() == 48


def test_pin_qcg_client_makes_a_private_log_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "lj75-shared-0009"
    out.mkdir()
    pin_qcg_client(out)
    assert (out / ".qcgpjm-client").is_dir()
    assert Path.cwd() == out
