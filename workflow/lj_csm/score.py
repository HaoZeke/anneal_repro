"""Hit rule, Wilson interval, and call PAR-2 for one campaign board.

The interval is the Wilson score used by the da7f9422 handoff:
z = 1.959963984540054,
centre (p + z^2/(2n)) / (1 + z^2/n),
margin z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n),
clamped to [0, 1]. Call PAR-2 is the mean of the charged calls on a hit
and twice the budget on a miss.
"""

from __future__ import annotations

import statistics

WILSON_Z = 1.959963984540054
TOLERANCE = 0.001


def wilson(hits: int, n: int, z: float = WILSON_Z) -> tuple[float, float]:
    if n <= 0:
        raise ValueError("wilson interval needs a positive sample")
    if hits < 0 or hits > n:
        raise ValueError("hits outside 0..n")
    probability = hits / n
    z2 = z * z
    denominator = 1.0 + z2 / n
    centre = (probability + z2 / (2.0 * n)) / denominator
    margin = (
        z
        * ((probability * (1.0 - probability) / n) + z2 / (4.0 * n * n)) ** 0.5
        / denominator
    )
    return max(0.0, centre - margin), min(1.0, centre + margin)


def is_hit(best: float, reference: float, tolerance: float = TOLERANCE) -> bool:
    return best <= reference + tolerance


def call_par2(force_to_hit: list[float | None], budget: int) -> float:
    if not force_to_hit:
        raise ValueError("call PAR-2 needs at least one seed")
    total = 0.0
    for charged in force_to_hit:
        total += float(budget) * 2.0 if charged is None else float(charged)
    return total / len(force_to_hit)


def median(values: list[float]) -> float:
    if not values:
        raise ValueError("median needs at least one value")
    return float(statistics.median(values))
