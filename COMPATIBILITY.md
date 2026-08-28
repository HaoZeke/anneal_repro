# Reproducibility compatibility contract

The `anneal/` directory is a vendored reproducibility target. Its dependency
contract is intentionally independent of the active `anneal` checkout.

| Component | Vendored reproducibility pin |
| --- | --- |
| `anneal` | `34fedcf208beed7557655ea2f78c108ef0f88d1f` |
| `eindir-core` | `091c6f7d6ea70821c3374152481fb9500e799af2` |
| `rgmin` | `1bbc5100a4b08270bd77d02cb7b6fbcaf906b94f` |
| `rgpot-core` | `65d5488f202e0c7b1b3aeddeb388b3d3ba707fcf` |

These revisions form the descriptor-based engine ABI 1.1 stack with layout
revision 3. The pin test checks the subrepo record, manifest, lockfile, and this
document together.

A change to any contract record requires an explicit update to all four
records.
