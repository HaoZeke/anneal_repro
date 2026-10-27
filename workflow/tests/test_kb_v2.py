"""Locks from the Snakemake knowledge base at 0be756ee."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SNAKE = [ROOT / "workflow" / "Snakefile", *sorted((ROOT / "workflow").rglob("*.smk"))]


def test_snakefiles_end_with_a_newline():
    for path in SNAKE:
        assert path.read_bytes().endswith(b"\n"), path


def test_no_stats_flag_in_the_port():
    roots = [
        ROOT / "workflow" / "Snakefile",
        ROOT / "workflow" / "rules",
        ROOT / "workflow" / "scripts",
        ROOT / "profiles",
        ROOT / ".github",
        ROOT / "pixi.toml",
        ROOT / "docs" / "running.md",
    ]
    for root in roots:
        paths = [root] if root.is_file() else root.rglob("*")
        for path in paths:
            if not path.is_file() or path.suffix in {".png", ".svg"}:
                continue
            assert "--stats" not in path.read_text(encoding="utf-8", errors="replace")


def test_rules_do_not_use_temp_checkpoints_groups_or_pipes():
    for path in SNAKE:
        text = path.read_text(encoding="utf-8")
        for token in ("temp(", "checkpoint", "group:", "pipe(", "service("):
            assert token not in text, f"{path.name} contains {token}"


def test_imported_rules_are_not_overridden_one_by_one():
    text = (ROOT / "workflow" / "Snakefile").read_text(encoding="utf-8")
    uses = [line.strip() for line in text.splitlines() if line.strip().startswith("use rule")]
    assert uses == ["use rule * from repro as repro_*"]


def test_ancient_is_not_applied_to_a_seal():
    for path in SNAKE:
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"ancient\((.*?)\)", text, re.S):
            body = match.group(1)
            assert "SHA256SUMS" not in body
            assert "TERMINAL_OK" not in body


def test_profiles_do_not_set_mem_beside_mem_mb():
    for path in (ROOT / "profiles").rglob("*.yaml"):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))

        def walk(node):
            if isinstance(node, dict):
                assert "mem" not in node
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(document)


def test_no_text_after_exec_job_in_a_jobscript():
    for root in (ROOT / "workflow" / "rules", ROOT / "profiles", ROOT / ".github"):
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if "{exec_job}" not in text:
                continue
            after = text.split("{exec_job}", 1)[1].strip()
            assert after == ""


def test_snakemake_and_sqlmodel_pins():
    text = (ROOT / "pixi.toml").read_text(encoding="utf-8")
    assert text.count('snakemake-minimal = ">=9.21.1,<10"') == 2
    assert 'sqlmodel = ">=0.0.37,<0.0.38"' in text


def test_public_anneal_pin_is_not_the_thin_bundle():
    for name in ("config.yaml", "smoke.yaml", "benchmarks.yaml"):
        text = (ROOT / "config" / name).read_text(encoding="utf-8")
        assert "anneal-3381f576.bundle" not in text
    config = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
    assert config["anneal_source_url"] == "https://github.com/HaoZeke/anneal"
    assert "anneal_source_commit" not in config
    assert "anneal_commit" not in config
    pin = (ROOT / "anneal" / ".gitrepo").read_text(encoding="utf-8")
    assert "commit = 36086e988c5a71c156ffcbde152bf321a6f5ef25" in pin
    assert config["repro_inputs_ready"] is False
    fetch = (ROOT / "workflow" / "scripts" / "fetch_anneal_source.py").read_text(encoding="utf-8")
    assert "refusing to build anneal from a bundle" in fetch


def test_ensemble_script_has_no_home_fallback():
    text = (ROOT / "anneal" / "scripts" / "elja_jcc_lj_ensemble.sh").read_text(encoding="utf-8")
    assert "HOME" not in text
