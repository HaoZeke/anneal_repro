# Reproducibility compatibility contract

The `anneal/` directory is a vendored reproducibility target. Its dependency
contract is intentionally independent of the active `anneal` checkout.

| Component | Vendored reproducibility pin |
| --- | --- |
| `eindir-core` | `0.5.2` |
| `rgpot-core` | `75896909589cb595a251271851e7c31bc6a9936e` |

The active optimizer stack uses `eindir-core 0.6.x` and a newer rgpot source
revision. Those sources are not interchangeable with the vendored package
without a compatibility verification and a new reproducibility release.

The pin test in `tests/test_compatibility_pins.py` checks the vendored manifest,
lockfile, and this document together. A change to any contract record requires
an explicit update to all three records.
