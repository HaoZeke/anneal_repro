# Reproducibility compatibility contract

The `anneal/` directory is a vendored reproducibility target. Its dependency
contract is intentionally independent of the active `anneal` checkout.

| Component | Vendored reproducibility pin |
| --- | --- |
| `eindir-core` | `513b8b7fdfaf63cca0b94b2f3316cf2c19a8daaa` |
| `xtsci-optimize` | `5aeb315af819bce40ec56f9e76b862fab64447fc` |
| `rgpot-core` | `857aa8e2b71d4365db516e3be9b31bb607b8e9d0` |

The vendored package uses the same ABI contract as the active optimizer stack.
The pin test checks the manifest, lockfile, and this document together.

A change to any contract record requires an explicit update to all three
records.
