from __future__ import annotations

import json
import subprocess
import sys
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
    assert commit == "36086e988c5a71c156ffcbde152bf321a6f5ef25"
    for name in ("config.yaml", "smoke.yaml", "lj_csm.yaml"):
        text = (ROOT / "config" / name).read_text(encoding="utf-8")
        assert "36086e988c5a71c156ffcbde152bf321a6f5ef25" not in text
        assert "anneal_commit:" not in text


def test_an_allowed_launch_is_not_stopped_by_the_handoff_gate():
    reason = block_reason(
        {
            "inputs_ready": False,
            "launch_allowed": True,
            "potential": "rgpot",
            "binary": "",
            "budget": 10,
            "out_root": "results/raw",
        }
    )
    assert reason == "rgpot binary is not configured"


def test_calibration_rule_does_not_read_the_point_file():
    text = (ROOT / "workflow" / "rules" / "paper_inputs.smk").read_text(encoding="utf-8")
    rule = text.split("rule lj_occupancy_calibration:", 1)[1].split("rule ", 1)[0]
    assert "lj38.points" not in rule
    script = (ROOT / "workflow" / "scripts" / "lj_occupancy_calibration.py").read_text(encoding="utf-8")
    assert "lj38.points" not in script.split("def main", 1)[1]


def test_closed_inputs_stop_before_the_binary_check():
    reason = block_reason(
        {
            "inputs_ready": False,
            "potential": "rgpot",
            "binary": "/usr/bin/python3",
            "budget": 10,
            "out_root": "results/raw",
        }
    )
    assert reason == "handoff/anneal-repro-inputs is not in this tree"


def test_v4_board_recomputes_and_v5_records_the_wrapper(tmp_path: Path):
    from workflow.scripts.board_stats import assert_board

    handoff = ROOT / "resources" / "campaigns" / "lj-v4"
    document = yaml.safe_load((handoff / "repro.yaml").read_text(encoding="utf-8"))
    board = next(item for item in document["campaigns"] if item["id"] == "v4_lj38_recommended")
    assert_board(handoff / board["handoff_csv"], board["expect"])

    def run(campaign: str, execution: str) -> dict:
        small = tmp_path / campaign / execution
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "workflow.scripts.run_repro_campaign",
                "--repro",
                f"resources/campaigns/{campaign}/repro.yaml",
                "--handoff",
                f"resources/campaigns/{campaign}",
                "--execution",
                execution,
                "--small-dir",
                str(small),
                "--anneal-commit",
                "4e11d29b375fb31bbd50f9c396e9e3124e6075b2",
                "--launch-searches",
                "false",
                "--mem-mb",
                "16000",
                "--runtime-min",
                "2880",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr
        return json.loads((small / "status.json").read_text(encoding="utf-8"))

    reproduced = run("lj-v4", "v4_lj38_recommended")
    assert reproduced["status"] == "reproduced"
    assert reproduced["measurement"] is True
    assert reproduced["launched"] is False
    assert reproduced["best_energy"] is None
    recorded = run("lj-v5", "v5_gmin_wrapper")
    assert recorded["status"] == "cli_recorded"
    assert recorded["measurement"] is False
    assert recorded["cli"]["wrapper"] == "gmin_run_one.py"
    assert "declared sha256" in recorded["manifest_note"]


def test_slurm_guard_rejects_the_stub_version():
    from workflow.scripts.require_slurm_plugin import version_ok

    assert version_ok("2.8.0")
    assert version_ok("2.8")
    assert not version_ok("0.0.0")
    assert not version_ok(None)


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
