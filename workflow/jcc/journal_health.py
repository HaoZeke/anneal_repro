#!/usr/bin/env python3
"""Report whether a cooperative ensemble is actually cooperating.

A coordinator journal is a sequence of frames, each a little-endian u64
length followed by a standard-framed Cap'n Proto ``CatalogRequest``. The
journal is written while the ensemble runs, so it answers questions that
the replica traces cannot: those are buffered in memory and serialized
only when a run ends.

Two properties separate a cooperating ensemble from four independent
searches wearing one campaign name. The first is the operation mix: a
run that only registers where it already is, without offering candidates
or recording transitions, is not sharing anything. The second is how
many distinct structures the candidate records contain, since
``record_current`` reregisters the occupied basin once per slice and a
replica that never leaves therefore fills the journal with copies of one
structure.

Both were measured at their floor on 2026-08-14 while a campaign looked
healthy from the outside: 521 records holding 10 distinct structures,
one of them 303 times, with 10 offers and 5 transitions.

Usage: journal_health.py CATALOG_REQUESTS_BIN CATALOG_CAPNP [--sample N]
"""

from __future__ import annotations

import argparse
import collections
import re
import struct
import subprocess
import sys
from pathlib import Path

OPERATIONS = (
    "recordVisit",
    "offerCandidate",
    "descriptorHole",
    "ledgerEvent",
    "policyState",
    "populationSubmit",
    "populationPlan",
    "recordTransition",
    "boundaryCrossing",
    "sample",
    "snapshot",
)
DESCRIPTOR = re.compile(r"descriptor = \[(.*?)\]", re.S)
REPLICA = re.compile(r"replica = ([0-9]+)")
CHARGED = re.compile(r"chargedWork = ([0-9]+)")
ENERGY = re.compile(r"energy = (-?[0-9.eE+-]+)")


def frames(path: Path) -> list[tuple[int, bytes]]:
    """Every framed request, as (length, payload)."""
    found: list[tuple[int, bytes]] = []
    with path.open("rb") as handle:
        while True:
            header = handle.read(8)
            if len(header) < 8:
                break
            (length,) = struct.unpack("<Q", header)
            if length == 0 or length > 256 * 1024 * 1024:
                break
            found.append((length, handle.read(length)))
    return found


def decode(payload: bytes, schema: Path) -> str:
    """Text rendering of one request, empty when it cannot be read."""
    result = subprocess.run(
        ["capnp", "decode", str(schema), "CatalogRequest"],
        input=payload,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.decode("utf-8", "replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("schema", type=Path)
    parser.add_argument("--sample", type=int, default=400)
    arguments = parser.parse_args(argv)

    all_frames = frames(arguments.journal)
    if not all_frames:
        print("journal holds no readable frame", file=sys.stderr)
        return 1
    print(f"frames: {len(all_frames)}")

    # Candidate records are the large frames and are read in full, because
    # their count is small and their content is the science. The rest are
    # sampled, since a poll differs from a poll only by a sequence number.
    large = [payload for length, payload in all_frames if length > 900]
    small = [payload for length, payload in all_frames if length <= 900]
    step = max(1, len(small) // arguments.sample) if small else 1
    sampled = small[::step][: arguments.sample]

    kinds: collections.Counter[str] = collections.Counter()
    descriptors: collections.Counter[tuple[float, ...]] = collections.Counter()
    progress: dict[str, list[int]] = collections.defaultdict(list)
    best: dict[str, float] = {}

    for payload in large + sampled:
        text = decode(payload, arguments.schema)
        if not text:
            kinds["<undecodable>"] += 1
            continue
        for name in OPERATIONS:
            if f"{name} = " in text:
                kinds[name] += 1
                break
        else:
            kinds["<unclassified>"] += 1
        match = DESCRIPTOR.search(text)
        if match:
            values = tuple(
                float(item)
                for item in match.group(1).replace("\n", " ").split(",")
                if item.strip()
            )
            descriptors[values] += 1
        replica = REPLICA.search(text)
        charged = CHARGED.search(text)
        if replica and charged:
            progress[replica.group(1)].append(int(charged.group(1)))
        energy = ENERGY.search(text)
        if replica and energy:
            value = float(energy.group(1))
            key = replica.group(1)
            best[key] = min(best.get(key, value), value)

    print(f"decoded in full: {len(large)}  sampled: {len(sampled)}")
    print("operations:")
    for name, count in kinds.most_common():
        print(f"  {name}: {count}")

    print(f"candidate records: {sum(descriptors.values())}")
    print(f"distinct structures: {len(descriptors)}")
    if descriptors:
        top = [count for _, count in descriptors.most_common(5)]
        print(f"  largest repeat counts: {top}")
    for replica in sorted(progress):
        charged = sorted(progress[replica])
        print(
            f"  replica {replica}: {len(charged)} records, "
            f"charged {charged[0]}..{charged[-1]}, best {best.get(replica)}"
        )

    # A cooperating run moves between basins and does not park. Absolute
    # floors do not express that, because a long run accumulates offers
    # and transitions while standing still; the informative quantities are
    # shares of its own record count.
    records = sum(descriptors.values())
    transitions = kinds.get("recordTransition", 0)
    faults = []
    if records:
        dominant = descriptors.most_common(1)[0][1] / records
        if dominant >= 0.25:
            faults.append(
                f"one structure holds {dominant:.0%} of registrations, the ensemble is parked"
            )
        if transitions <= 0.01 * records:
            faults.append(
                f"{transitions} transitions against {records} registrations, "
                "it is not moving between basins"
            )
    idle = [replica for replica in sorted(progress) if len(progress[replica]) <= 1]
    if idle:
        faults.append(f"replicas contributing nothing: {', '.join(idle)}")
    print(f"verdict: {'cooperating' if not faults else 'NOT cooperating'}")
    for fault in faults:
        print(f"  {fault}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
