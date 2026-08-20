from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "anneal" / "Cargo.toml"
CONTRACT = ROOT / "COMPATIBILITY.md"


def test_vendored_compatibility_contract_is_explicit() -> None:
    manifest = MANIFEST.read_text()
    contract = CONTRACT.read_text()

    assert 'eindir-core = { version = "0.5.2" }' in manifest
    assert 'rev = "75896909589cb595a251271851e7c31bc6a9936e"' in manifest
    assert "`eindir-core` | `0.5.2`" in contract
    assert "`rgpot-core` | `75896909589cb595a251271851e7c31bc6a9936e`" in contract
