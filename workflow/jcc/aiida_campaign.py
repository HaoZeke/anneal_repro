#!/usr/bin/env python3
"""JCC mechanism-probe campaigns through AiiDA, provenance first.

Every failure mode the hand-rolled and rule-based drivers hit was a
provenance failure: a stale commit stamp, an environment flag that did
not reach the job, a pre-created directory. Here each ensemble is a
shell job node whose inputs (commit, mechanism flag, seed base,
budget) and outputs (the sealed marker, the qualification file) are
nodes in the provenance graph, and the campaign is queryable after the
fact instead of reconstructed from log archaeology.

Setup, once per host (an isolated venv, then a broker-less sqlite
profile and a Slurm-backed localhost computer; the venv sidesteps the
main environment's solver pins)::

    python3 -m venv ~/aiida-venv
    ~/aiida-venv/bin/pip install 'aiida-core>=2.6,<3' 'aiida-shell>=0.8'
    ~/aiida-venv/bin/python workflow/jcc/aiida_campaign.py setup

Launch a probe (pairs identical but for one environment flag)::

    ~/aiida-venv/bin/python workflow/jcc/aiida_campaign.py probe \
        --commit <full-sha> --mechanism CATALOG_HISTO_SCREEN \
        --campaign histo-2026 --ensembles 4 --budget 4000000 \
        --seed-base 500000

The process blocks while jobs run under Slurm; hold it in a named
tmux. Verdict and provenance archive::

    ~/aiida-venv/bin/python workflow/jcc/aiida_campaign.py verdict \
        --campaign histo-2026
"""

from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys

HOME = pathlib.Path.home()
TREE = pathlib.Path(os.environ.get("LJ_TREE", HOME / "anneal-build" / "anneal"))
OUT_ROOT = pathlib.Path(os.environ.get("LJ_OUT", HOME / "ljwork" / "jcc"))
REPRO = pathlib.Path(os.environ.get("ANNEAL_REPRO_ROOT", HOME / "anneal_repro"))
QUALIFIER_PYTHON = os.environ.get(
    "JCC_QUALIFIER_PYTHON",
    str(HOME / "rgpot" / ".pixi" / "envs" / "xtbbld" / "bin" / "python"),
)
PROFILE = "jcc"
COMPUTER = "elja-slurm"


def ensure_profile() -> None:
    from aiida.manage.configuration import get_config
    from aiida.common.exceptions import MissingConfigurationError

    try:
        profiles = [profile.name for profile in get_config().profiles]
    except MissingConfigurationError:
        profiles = []
    if PROFILE not in profiles:
        verdi = str(pathlib.Path(sys.executable).parent / "verdi")
        subprocess.run([verdi, "presto", "--profile-name", PROFILE], check=True)


def load(profile: str = PROFILE):
    from aiida import load_profile

    return load_profile(profile)


def ensure_computer():
    """A Slurm computer on this host: local transport, sbatch scheduler."""
    from aiida import orm
    from aiida.common.exceptions import NotExistent

    try:
        return orm.load_computer(COMPUTER)
    except NotExistent:
        pass
    computer = orm.Computer(
        label=COMPUTER,
        hostname="localhost",
        transport_type="core.local",
        scheduler_type="core.slurm",
        workdir=str(OUT_ROOT / "aiida"),
    )
    computer.store()
    computer.set_minimum_job_poll_interval(30)
    computer.configure()
    return computer


def radius(system: int) -> str:
    return subprocess.run(
        [
            QUALIFIER_PYTHON,
            str(REPRO / "workflow" / "jcc" / "read_census_radius.py"),
            str(REPRO / "results_jcc" / "calibration" / f"lj{system}.json"),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def launch_probe(arguments: argparse.Namespace) -> None:
    from aiida_shell import launch_shell_job

    load()
    computer = ensure_computer()
    census_radius = radius(arguments.system)
    (TREE / "SOURCE_COMMIT").write_text(arguments.commit + "\n")
    results = {}
    for arm, flag in (("on", "1"), ("off", "")):
        for index in range(arguments.ensembles):
            environment = {
                "LJ_ROOT": str(TREE),
                "LJ_OUT": str(OUT_ROOT),
                "ANNEAL_REPRO_ROOT": str(REPRO),
                "CATALOG_CAMPAIGN": f"{arguments.campaign}-{arm}",
                "SEED_OFFSET_BASE": str(arguments.seed_base),
                "JCC_QUALIFIER_PYTHON": QUALIFIER_PYTHON,
            }
            if flag:
                environment[arguments.mechanism] = flag
            label = f"{arguments.campaign}-{arm}-{index:04d}"
            results[label], node = launch_shell_job(
                str(TREE / "scripts" / "elja_jcc_lj_ensemble.sh"),
                arguments=(
                    f"{arguments.system} {arguments.budget} shared "
                    f"{index} {census_radius}"
                ),
                metadata={
                    "label": label,
                    "computer": computer,
                    "options": {
                        "environment_variables": environment,
                        "max_wallclock_seconds": 48 * 3600,
                        "queue_name": "s-normal",
                        "account": "chem-ui",
                        "resources": {
                            "num_machines": 1,
                            "num_mpiprocs_per_machine": 1,
                            "num_cores_per_machine": 5,
                        },
                        "max_memory_kb": 16 * 1024 * 1024,
                    },
                },
                submit=False,
            )
            print(f"launched {label}: node {node.pk}", flush=True)
    print("probe complete", flush=True)


def verdict(arguments: argparse.Namespace) -> None:
    load()
    lines = [f"campaign {arguments.campaign}"]
    for arm in ("on", "off"):
        lines.append(f"arm {arm}:")
        arm_root = OUT_ROOT / f"{arguments.campaign}-{arm}" / f"lj{arguments.system}" / "shared"
        for ensemble in sorted(arm_root.glob(f"lj{arguments.system}-shared-*")):
            sealed = (ensemble / "TERMINAL_OK").is_file()
            bests = []
            for out in sorted(ensemble.glob("workers/replica-*.out")):
                for token in out.read_text().splitlines():
                    if "deepest" in token:
                        bests.append(token.split("deepest")[-1].split()[0])
            fired = sum(
                trace.read_text().count("histo")
                for trace in ensemble.glob("traces/replica-*.jsonl")
            )
            lines.append(
                f"  {ensemble.name} sealed={sealed} "
                f"best={min(bests, key=float) if bests else 'none'} "
                f"mech_hits={fired}"
            )
    report = "\n".join(lines)
    out = REPRO / "results_jcc" / arguments.campaign / "verdict.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report + "\n")
    print(report)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup")
    probe = commands.add_parser("probe")
    probe.add_argument("--commit", required=True)
    probe.add_argument("--mechanism", default="CATALOG_HISTO_SCREEN")
    probe.add_argument("--campaign", default="mech-probe")
    probe.add_argument("--ensembles", type=int, default=4)
    probe.add_argument("--budget", type=int, default=4_000_000)
    probe.add_argument("--seed-base", type=int, default=500_000)
    probe.add_argument("--system", type=int, default=75)
    verdict_parser = commands.add_parser("verdict")
    verdict_parser.add_argument("--campaign", required=True)
    verdict_parser.add_argument("--system", type=int, default=75)
    arguments = parser.parse_args()
    if arguments.command == "setup":
        ensure_profile()
        load()
        ensure_computer()
        print("aiida profile and computer ready")
        return 0
    if arguments.command == "probe":
        launch_probe(arguments)
        return 0
    if arguments.command == "verdict":
        verdict(arguments)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
