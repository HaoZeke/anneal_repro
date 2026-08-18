#!/usr/bin/env python3
"""Run one occupancy ensemble as a pilot job inside a Slurm allocation.

The launcher this replaces forks every replica with `&`, waits on pids,
and polls the coordinator's log for an address. Three things follow
from that which a pilot job does not have.

It cannot leave one node. The coordinator binds loopback and so do the
brains, so an allocation of two nodes would have half its replicas
unable to reach consensus, and the rule asked for one node with
forty-eight cores to hold forty-eight replicas and a coordinator.

It cannot restart a replica that dies. A two-day allocation loses
whatever that replica held and finishes with a hole in the ensemble.

It binds nothing. The wave and the coordinator compete for the same
cores with no affinity.

QCG-PilotJob takes the allocation and schedules inside it: coordinator
first, then the wave, one core each, placed across every node.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time


def coordinator_endpoint(log: pathlib.Path, timeout: float) -> str:
    """Address the coordinator published, or raise.

    Read from its structured output rather than grepped from a mixed
    log, and separated from "died on startup", which the old poll could
    not distinguish from "not ready yet".
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if log.exists():
            for line in log.read_text().splitlines():
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if isinstance(record, dict) and record.get("addr"):
                    return str(record["addr"])
        time.sleep(0.5)
    raise TimeoutError(f"coordinator published no address in {timeout}s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", required=True)
    parser.add_argument("--server", required=True)
    parser.add_argument("--replica-script", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--campaign", required=True)
    parser.add_argument("--ensemble", required=True)
    parser.add_argument("--n-points", type=int, required=True)
    parser.add_argument("--replicas", type=int, required=True)
    parser.add_argument("--wave", type=int, required=True)
    parser.add_argument("--per-replica", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--capacity", type=int, default=64)
    parser.add_argument("--census-radius", type=float, required=True)
    parser.add_argument("--brain-port-base", type=int, default=45000)
    parser.add_argument("--seed-base", type=int, default=0)
    parser.add_argument(
        "--bind",
        default=os.environ.get("OCC_BIND", "0.0.0.0"),
        help="address the coordinator binds; loopback confines the "
        "ensemble to one node whatever the allocation says",
    )
    args = parser.parse_args()

    try:
        from qcg.pilotjob.api.job import Jobs
        from qcg.pilotjob.api.manager import LocalManager
    except ImportError:
        print("qcg-pilotjob missing; `pixi install` in anneal_repro", file=sys.stderr)
        return 2

    out = pathlib.Path(args.out)
    (out / "workers").mkdir(parents=True, exist_ok=True)
    rendezvous = out / "rendezvous"
    rendezvous.mkdir(parents=True, exist_ok=True)
    for stale in rendezvous.iterdir():
        stale.unlink()

    manager = LocalManager(cfg={"log_level": "info"}, server_args=["--wd", str(out)])
    try:
        resources = manager.resources()
        cores = resources.get("total_cores", 0)
        print(f"pilot resources: {resources}", flush=True)
        if cores < args.wave + 1:
            print(
                f"allocation has {cores} cores; a wave of {args.wave} plus the "
                "coordinator does not fit and would oversubscribe",
                file=sys.stderr,
            )
            return 3

        coordinator = Jobs()
        coordinator.add(
            name="coordinator",
            exec=args.server,
            args=[
                f"{args.bind}:0",
                str(args.n_points),
                str(args.capacity),
                str(args.census_radius),
                str(args.budget),
                args.campaign,
                args.ensemble,
                ",".join(str(r) for r in range(args.replicas)),
                str(out / "state"),
            ],
            stdout=str(out / "coordinator.jsonl"),
            stderr=str(out / "coordinator.err"),
            numCores=1,
        )
        coordinator_id = manager.submit(coordinator)
        endpoint = coordinator_endpoint(out / "coordinator.jsonl", timeout=180.0)
        print(f"coordinator at {endpoint}", flush=True)

        wave = Jobs()
        wave.add(
            name="replica",
            exec=args.replica_script,
            stdout=str(out / "workers" / "replica-${it}.out"),
            stderr=str(out / "workers" / "replica-${it}.err"),
            numCores=1,
            iteration={"stop": args.replicas},
            env={
                **os.environ,
                "CATALOG_RPC": endpoint,
                "CATALOG_CAMPAIGN": args.campaign,
                "CATALOG_ENSEMBLE": args.ensemble,
                "OCC_REPLICA": "${it}",
                "OCC_WAVE": str(args.wave),
                "OCC_RENDEZVOUS": str(rendezvous),
                "OCC_BIN": args.binary,
                "OCC_ARGS": f"{args.n_points} {args.per_replica} 1 rec",
                "OCC_BRAIN_PORT_BASE": str(args.brain_port_base),
                "SEED_OFFSET": str(args.seed_base),
            },
        )
        wave_ids = manager.submit(wave)
        manager.wait4(wave_ids)

        info = manager.info(wave_ids)
        failed = [
            name
            for name, job in info.get("jobs", {}).items()
            if job.get("data", {}).get("status") != "SUCCEED"
        ]
        manager.cancel(coordinator_id)
        if failed:
            print(f"replicas did not succeed: {failed}", file=sys.stderr)
            return 1
    finally:
        manager.finish()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
