#!/usr/bin/env python3
"""Run one occupancy ensemble as a pilot job inside a Slurm allocation.

QCG-PilotJob counts SLURM_TASKS_PER_NODE. A 48-replica wave therefore
needs an allocation of 48 tasks, one core each. The coordinator is an
RPC process, not a 49th exclusive core: it is started as a local
subprocess of this launcher so the 48 slots stay on the 48 replicas.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shlex
import subprocess
import sys
import time


def slurm_task_slots() -> int | None:
    """QCG counts SLURM_TASKS_PER_NODE. A Snakemake jobstep can report 1."""
    raw = os.environ.get("SLURM_JOB_CPUS_PER_NODE") or os.environ.get(
        "SLURM_CPUS_ON_NODE"
    )
    if raw:
        token = raw.split("(", 1)[0].split(",", 1)[0].strip()
        if token.isdigit():
            cpus = int(token)
            if cpus >= 2:
                return cpus // 2 if cpus % 2 == 0 and cpus >= 96 else cpus
    ntasks = os.environ.get("SLURM_NTASKS")
    if ntasks and ntasks.isdigit() and int(ntasks) >= 1:
        return int(ntasks)
    return None


def pin_qcg_client(out: pathlib.Path) -> None:
    """Give LocalManager a private cwd so concurrent ensembles do not race.

    The client writes ``./.qcgpjm-client/api.log``. Three
    occupancy_ensemble jobs whose process cwd is anneal_repro collide
    there. The service already takes ``--wd out``.
    """
    os.makedirs(out / ".qcgpjm-client", exist_ok=True)
    os.chdir(out)


def ledger_budget(paper_budget: int, replicas: int) -> int:
    """Coordinator total work must divide across replicas.

    The paper force budget is the campaign target. The ledger is the
    largest multiple of the replica count that does not exceed it.
    """
    if replicas < 1:
        raise ValueError("replicas must be at least 1")
    return (paper_budget // replicas) * replicas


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

    replica_script = str(pathlib.Path(args.replica_script).resolve())
    binary = str(pathlib.Path(args.binary).resolve())
    server = str(pathlib.Path(args.server).resolve())
    total_work = ledger_budget(args.budget, args.replicas)
    per_replica = total_work // args.replicas

    coord_out = (out / "coordinator.jsonl").open("w")
    coord_err = (out / "coordinator.err").open("w")
    coord_cmd = [
        server,
        f"{args.bind}:0",
        str(args.n_points),
        str(args.capacity),
        str(args.census_radius),
        str(total_work),
        args.campaign,
        args.ensemble,
        ",".join(str(r) for r in range(args.replicas)),
        str(out / "state"),
    ]
    # File-backed stdout is block-buffered; line-buffer so the bind
    # address is visible before the 180s poll expires.
    if pathlib.Path("/usr/bin/stdbuf").is_file():
        coord_cmd = ["/usr/bin/stdbuf", "-oL", "-eL", *coord_cmd]
    coordinator = subprocess.Popen(
        coord_cmd,
        stdout=coord_out,
        stderr=coord_err,
    )
    manager = None
    try:
        time.sleep(0.2)
        if coordinator.poll() is not None:
            err = (out / "coordinator.err").read_text().strip()
            print(
                "coordinator exited before publishing an address"
                + (f": {err}" if err else ""),
                file=sys.stderr,
            )
            return 4
        endpoint = coordinator_endpoint(out / "coordinator.jsonl", timeout=180.0)
        print(f"coordinator at {endpoint}", flush=True)

        slots = slurm_task_slots()
        if slots is not None and slots >= args.wave:
            os.environ["SLURM_TASKS_PER_NODE"] = str(args.wave)
        pin_qcg_client(out)
        manager = LocalManager(cfg={"log_level": "info"}, server_args=["--wd", str(out)])
        resources = manager.resources()
        cores = int(resources.get("total_cores", 0) or 0)
        if slots is not None:
            cores = max(cores, slots if slots <= 128 else args.wave)
        print(f"pilot resources: {resources} slurm_slots={slots}", flush=True)
        if cores < args.wave:
            print(
                f"allocation has {cores} tasks; a wave of {args.wave} "
                "does not fit",
                file=sys.stderr,
            )
            return 3

        # The simple Jobs.add API has no env= field. The replica reads
        # OCC_* from the environment, so the iteration is a bash script
        # that exports them and execs the replica. ${it} is substituted
        # by the manager before the script runs.
        replica_script_body = "\n".join(
            [
                "#!/bin/bash",
                "set -euo pipefail",
                f"export CATALOG_RPC={shlex.quote(endpoint)}",
                f"export CATALOG_CAMPAIGN={shlex.quote(args.campaign)}",
                f"export CATALOG_ENSEMBLE={shlex.quote(args.ensemble)}",
                'export OCC_REPLICA="${it}"',
                f"export OCC_WAVE={shlex.quote(str(args.wave))}",
                f"export OCC_RENDEZVOUS={shlex.quote(str(rendezvous))}",
                f"export OCC_BIN={shlex.quote(binary)}",
                f"export OCC_ARGS={shlex.quote(f'{args.n_points} {per_replica} 1 rec')}",
                f"export OCC_BRAIN_PORT_BASE={shlex.quote(str(args.brain_port_base))}",
                f"export SEED_OFFSET={shlex.quote(str(args.seed_base))}",
                f"exec {shlex.quote(replica_script)}",
            ]
        )
        wave = Jobs()
        wave.add(
            name="replica",
            script=replica_script_body,
            stdout=str(out / "workers" / "replica-${it}.out"),
            stderr=str(out / "workers" / "replica-${it}.err"),
            numCores=1,
            iteration={"stop": args.replicas},
        )
        wave_ids = manager.submit(wave)
        manager.wait4(wave_ids)

        info = manager.info(wave_ids)
        failed = [
            name
            for name, job in info.get("jobs", {}).items()
            if job.get("data", {}).get("status") != "SUCCEED"
        ]
        if failed:
            print(f"replicas did not succeed: {failed}", file=sys.stderr)
            return 1
        (out / "TERMINAL_OK").write_text("ok\n")
    finally:
        if manager is not None:
            manager.finish()
        if coordinator.poll() is None:
            coordinator.terminate()
            try:
                coordinator.wait(timeout=15)
            except subprocess.TimeoutExpired:
                coordinator.kill()
        coord_out.close()
        coord_err.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
