from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "anneal" / "Cargo.toml"
LOCKFILE = ROOT / "anneal" / "Cargo.lock"
CONTRACT = ROOT / "COMPATIBILITY.md"


def test_vendored_compatibility_contract_is_explicit() -> None:
    manifest = MANIFEST.read_text()
    contract = CONTRACT.read_text()

    assert 'eindir-core = { version = "0.5.2" }' in manifest
    assert 'rev = "75896909589cb595a251271851e7c31bc6a9936e"' in manifest
    assert "`eindir-core` | `0.5.2`" in contract
    assert "`rgpot-core` | `75896909589cb595a251271851e7c31bc6a9936e`" in contract

    lockfile = LOCKFILE.read_text()
    assert (
        'name = "eindir-core"\nversion = "0.5.2"\n'
        'source = "registry+https://github.com/rust-lang/crates.io-index"'
    ) in lockfile
    assert (
        'name = "rgpot-core"\nversion = "3.0.2"\n'
        'source = "git+https://github.com/OmniPotentRPC/rgpot.git?'
        'rev=75896909589cb595a251271851e7c31bc6a9936e#'
        '75896909589cb595a251271851e7c31bc6a9936e"'
    ) in lockfile
