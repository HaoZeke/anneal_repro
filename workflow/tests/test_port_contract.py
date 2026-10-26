from __future__ import annotations

from pathlib import Path

import yaml

from workflow.jcc.finalize_production import TERMINAL_PAYLOAD
from workflow.scripts.cells import block_reason
from workflow.scripts.config_stack import default_stack, load_stack
from workflow.scripts.seal_job import seal
from workflow.scripts.validate_config import validate_config
from workflow.scripts.vendor_pin import commit_from_gitrepo
from workflow.scripts.water_v7_summary import assert_matches_repro, summarize

ROOT = Path(__file__).resolve().parents[2]


def test_water_v7_summary_matches_the_published_intervals():
    handoff = ROOT / "resources" / "campaigns" / "water-v7"
    document = yaml.safe_load((handoff / "repro.yaml").read_text(encoding="utf-8"))
    assert_matches_repro(summarize(handoff), document)


def test_full_and_smoke_configs_match_the_schema():
    validate_config(load_stack(default_stack(ROOT, smoke=False)), ROOT)
    validate_config(load_stack(default_stack(ROOT, smoke=True)), ROOT)


def test_campaign_entry_points_are_gone():
    assert not (ROOT / "workflow" / "jcc" / "campaign.smk").exists()
    assert not (ROOT / "workflow" / "jcc" / "occupancy.smk").exists()


def test_vendor_pin_reads_the_subrepo_commit():
    commit = commit_from_gitrepo((ROOT / "anneal" / ".gitrepo").read_text())
    assert commit == "4e11d29b375fb31bbd50f9c396e9e3124e6075b2"


def test_search_cell_without_a_binary_exits_closed():
    reason = block_reason(
        {
            "potential": "rgpot",
            "binary": "",
            "budget": 10,
            "out_root": "results/raw",
        }
    )
    assert reason == "rgpot binary is not configured"


def test_non_rgpot_potential_is_refused():
    reason = block_reason({"potential": "morse-builtin", "binary": "", "budget": 10})
    assert "rgpot" in reason


def test_seal_writes_terminal_payload_and_rejects_a_symlink(tmp_path: Path):
    small = tmp_path / "small"
    small.mkdir()
    (small / "status.json").write_text("{}\n", encoding="utf-8")
    config = tmp_path / "config.yaml"
    config.write_text("schema_version: 1\n", encoding="utf-8")
    from workflow.scripts.seal_job import job_fields

    seal(
        small,
        None,
        None,
        job_fields(
            anneal_commit="4e11d29b375fb31bbd50f9c396e9e3124e6075b2",
            config_path=config,
            seed=0,
            budget=0,
            system="test",
            method="analysis",
            mechanism="",
            mem_mb=0,
            runtime_min=1,
        ),
    )
    assert (small / "TERMINAL_OK").read_bytes() == TERMINAL_PAYLOAD
    assert (small / "SHA256SUMS").read_text().count("\n") >= 3
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / "escape").symlink_to(tmp_path)
    try:
        seal(linked, None, None, {"cpu_model": "x"})
    except SystemExit as error:
        assert "symlink" in str(error)
    else:
        raise AssertionError("symlink seal should fail")


def test_profiles_keep_occupancy_memory_unset_and_slurm_jobs():
    elja = yaml.safe_load((ROOT / "profiles" / "elja" / "config.yaml").read_text())
    terra = yaml.safe_load((ROOT / "profiles" / "terra" / "config.yaml").read_text())
    assert elja["executor"] == "slurm"
    assert terra["executor"] == "slurm"
    assert "cores" not in elja
    assert "cores" not in terra
    occupancy = elja["set-resources"]["occupancy_ensemble"]
    assert occupancy["mem_mb"] == 0
    assert occupancy["runtime"] == 5760
    assert "occupancy_ensemble" not in terra["set-resources"]
    assert elja["default-resources"]["slurm_account"] == "chem-ui"
    assert "slurm_account" not in terra["default-resources"]
    assert elja["restart-times"] == 0
    assert elja["slurm-no-requeue"] is True
    rule = (ROOT / "workflow" / "rules" / "lj.smk").read_text()
    occupancy_rule = rule.split("rule occupancy_ensemble:", 1)[1]
    assert "mem_mb=0" in occupancy_rule
    assert "runtime=" not in occupancy_rule
