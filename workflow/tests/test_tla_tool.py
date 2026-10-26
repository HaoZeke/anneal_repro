import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXPECTED_SHA1 = "bee4a54f3ee3d4afc347c3240ec2d9e93b075104"


def test_tla_checker_is_pinned_in_deposit():
    jar = ROOT / "tools" / "tla2tools-1.7.4.jar"
    assert jar.is_file()
    assert hashlib.sha1(jar.read_bytes()).hexdigest() == EXPECTED_SHA1


def test_workflow_does_not_fetch_mutable_tla_nightly():
    snakefile = (ROOT / "workflow" / "Snakefile").read_text()
    rules = (ROOT / "workflow" / "rules" / "proofs.smk").read_text()
    assert "nightly.tlapl.us" not in snakefile
    assert "nightly.tlapl.us" not in rules
    assert "tools/tla2tools-1.7.4.jar" in rules
