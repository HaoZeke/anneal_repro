#!/usr/bin/env python3
"""Summarize what the replicas of one ensemble actually did.

The complement of ``journal_health``: that reads the coordinator's live
journal, this reads the replica traces written when a run ends, which is
where policy decisions, proposal families, and population events are
recorded. A cooperating ensemble shows policy roles beyond local work,
proposal families beyond local, and population epochs that closed; the
2026-08-14 deadlocked runs showed sixty thousand pending events on one
replica and empty policy fields everywhere else.

Usage: trace_health.py TRACES_DIR
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

FIELDS = (
    "slice_policy_role",
    "slice_policy_reason",
    "slice_proposal_family",
    "policy_relation",
    "population_selection",
)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    traces = sorted(Path(argv[1]).glob("replica-*.jsonl"))
    if not traces:
        print("no replica traces found", file=sys.stderr)
        return 1
    for trace in traces:
        kinds: collections.Counter[str] = collections.Counter()
        values: dict[str, collections.Counter[str]] = {
            field: collections.Counter() for field in FIELDS
        }
        events = 0
        for line in trace.open(encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            events += 1
            kinds[record.get("kind", "?")] += 1
            for field in FIELDS:
                value = record.get(field)
                if value is not None:
                    values[field][str(value)] += 1
        print(f"{trace.name}: {events} events")
        print(f"  kinds: {dict(kinds.most_common(8))}")
        for field in FIELDS:
            if values[field]:
                print(f"  {field}: {dict(values[field].most_common(6))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
