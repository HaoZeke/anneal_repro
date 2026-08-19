"""Coordinator ledger work must divide across the replica wave."""

from workflow.scripts.occupancy_pilot import ledger_budget


def test_paper_four_million_is_not_a_multiple_of_48():
    assert 4_000_000 % 48 != 0


def test_ledger_budget_is_the_largest_multiple_at_or_below_the_paper_target():
    assert ledger_budget(4_000_000, 48) == 3_999_984
    assert ledger_budget(400_000, 48) == 399_984
    assert ledger_budget(4_000_000, 48) % 48 == 0
    assert ledger_budget(4_000_000, 48) // 48 == 83_333


def test_already_divisible_budget_is_unchanged():
    assert ledger_budget(48, 48) == 48
