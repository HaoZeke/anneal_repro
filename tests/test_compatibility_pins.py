from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "anneal" / "Cargo.toml"
LOCKFILE = ROOT / "anneal" / "Cargo.lock"
SUBREPO = ROOT / "anneal" / ".gitrepo"
CONTRACT = ROOT / "COMPATIBILITY.md"


def test_vendored_compatibility_contract_is_explicit() -> None:
    manifest = MANIFEST.read_text()
    contract = CONTRACT.read_text()

    assert 'rev = "091c6f7d6ea70821c3374152481fb9500e799af2"' in manifest
    assert 'rev = "1bbc5100a4b08270bd77d02cb7b6fbcaf906b94f"' in manifest
    assert 'rev = "65d5488f202e0c7b1b3aeddeb388b3d3ba707fcf"' in manifest
    assert "xtsci-optimize" not in manifest
    assert "`anneal` | `5a70f025a81f9ac0d2cc681cb346ea5822182285`" in contract
    assert "`eindir-core` | `091c6f7d6ea70821c3374152481fb9500e799af2`" in contract
    assert "`rgmin` | `1bbc5100a4b08270bd77d02cb7b6fbcaf906b94f`" in contract
    assert "`rgpot-core` | `65d5488f202e0c7b1b3aeddeb388b3d3ba707fcf`" in contract
    assert "commit = 5a70f025a81f9ac0d2cc681cb346ea5822182285" in SUBREPO.read_text()

    lockfile = LOCKFILE.read_text()
    assert (
        'name = "eindir-core"\nversion = "0.6.0"\n'
        'source = "git+https://github.com/HaoZeke/eindir.git?rev='
        '091c6f7d6ea70821c3374152481fb9500e799af2#'
        '091c6f7d6ea70821c3374152481fb9500e799af2"'
    ) in lockfile
    assert (
        'name = "rgmin"\nversion = "0.2.0"\n'
        'source = "git+https://github.com/HaoZeke/rgmin.git?rev='
        '1bbc5100a4b08270bd77d02cb7b6fbcaf906b94f#'
        '1bbc5100a4b08270bd77d02cb7b6fbcaf906b94f"'
    ) in lockfile
    assert (
        'name = "rgpot-core"\nversion = "3.0.2"\n'
        'source = "git+https://github.com/HaoZeke/potlib.git?rev='
        '65d5488f202e0c7b1b3aeddeb388b3d3ba707fcf#'
        '65d5488f202e0c7b1b3aeddeb388b3d3ba707fcf"'
    ) in lockfile
    assert "xtsci-optimize" not in lockfile
