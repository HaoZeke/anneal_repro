import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_sota_shard_rule_depends_on_vendored_anneal_pin():
    """Stale shards from an older vendored anneal must invalidate on re-vendor.

    The shard rule carries the vendored commit as a param, so snakemake's
    param rerun trigger regenerates every shard when anneal/.gitrepo moves.
    """
    snakefile = (ROOT / "workflow" / "Snakefile").read_text()
    rule = re.search(r"rule sota_shard:.*?shell:", snakefile, re.S)
    assert rule, "sota_shard rule missing"
    assert "vendor_pin=anneal_vendor_pin()" in rule.group(0)


def test_anneal_vendor_pin_reads_gitrepo_commit():
    snakefile = (ROOT / "workflow" / "Snakefile").read_text()
    assert 'startswith("commit =")' in snakefile
    gitrepo = (ROOT / "anneal" / ".gitrepo").read_text()
    commits = [
        line.split("=", 1)[1].strip()
        for line in gitrepo.splitlines()
        if line.strip().startswith("commit =")
    ]
    assert len(commits) == 1 and len(commits[0]) == 40
