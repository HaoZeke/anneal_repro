from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "anneal" / "Cargo.toml"
LOCKFILE = ROOT / "anneal" / "Cargo.lock"
CONTRACT = ROOT / "COMPATIBILITY.md"


def test_vendored_compatibility_contract_is_explicit() -> None:
    manifest = MANIFEST.read_text()
    contract = CONTRACT.read_text()

    assert 'rev = "513b8b7fdfaf63cca0b94b2f3316cf2c19a8daaa"' in manifest
    assert 'rev = "5aeb315af819bce40ec56f9e76b862fab64447fc"' in manifest
    assert 'rev = "857aa8e2b71d4365db516e3be9b31bb607b8e9d0"' in manifest
    assert "`eindir-core` | `513b8b7fdfaf63cca0b94b2f3316cf2c19a8daaa`" in contract
    assert "`xtsci-optimize` | `5aeb315af819bce40ec56f9e76b862fab64447fc`" in contract
    assert "`rgpot-core` | `857aa8e2b71d4365db516e3be9b31bb607b8e9d0`" in contract

    lockfile = LOCKFILE.read_text()
    assert (
        'name = "eindir-core"\nversion = "0.6.0"\n'
        'source = "git+https://github.com/HaoZeke/eindir.git?rev='
        '513b8b7fdfaf63cca0b94b2f3316cf2c19a8daaa#'
        '513b8b7fdfaf63cca0b94b2f3316cf2c19a8daaa"'
    ) in lockfile
    assert (
        'name = "rgpot-core"\nversion = "3.0.2"\n'
        'source = "git+https://github.com/OmniPotentRPC/rgpot.git?'
        'rev=857aa8e2b71d4365db516e3be9b31bb607b8e9d0#'
        '857aa8e2b71d4365db516e3be9b31bb607b8e9d0"'
    ) in lockfile
    assert (
        'name = "xtsci-optimize"\nversion = "0.1.0"\n'
        'source = "git+https://github.com/HaoZeke/xtsci-optimize.git?rev='
        '5aeb315af819bce40ec56f9e76b862fab64447fc#'
        '5aeb315af819bce40ec56f9e76b862fab64447fc"'
    ) in lockfile
