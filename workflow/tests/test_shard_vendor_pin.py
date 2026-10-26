import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_sota_shard_rule_depends_on_vendored_anneal_pin():
    """Stale shards from an older vendored anneal must invalidate on re-vendor.

    The shard rule takes results/vendor.pin as an input, so a new subrepo
    commit changes the checksum and regenerates every shard.
    """
    rules = (ROOT / "workflow" / "rules" / "cutest.smk").read_text()
    rule = re.search(r"rule sota_shard:.*?(?=\nrule |\Z)", rules, re.S)
    assert rule, "sota_shard rule missing"
    assert "vendor.pin" in rule.group(0)


def test_anneal_vendor_pin_reads_gitrepo_commit():
    script = (ROOT / "workflow" / "scripts" / "vendor_pin.py").read_text()
    assert 'startswith("commit =")' in script
    gitrepo = (ROOT / "anneal" / ".gitrepo").read_text()
    commits = [
        line.split("=", 1)[1].strip()
        for line in gitrepo.splitlines()
        if line.strip().startswith("commit =")
    ]
    assert len(commits) == 1 and len(commits[0]) == 40
