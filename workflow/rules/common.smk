# Helpers and validation. This file defines no rules.
# Conda is intentionally absent. The Pixi lock is the environment
# (snakemake issue 3915). Running steps use a short run block so lint can
# see the software boundary without a second solver.

import sys
from pathlib import Path

_workdir = Path.cwd()
if str(_workdir) not in sys.path:
    sys.path.insert(0, str(_workdir))

import yaml
from jsonschema import Draft202012Validator

from workflow.scripts.require_slurm_plugin import require_slurm_plugin
from workflow.scripts.vendor_pin import commit_from_gitrepo

# The anneal pin is anneal/.gitrepo. Config files do not restate it.
_ANNEAL_PIN = commit_from_gitrepo(Path("anneal/.gitrepo").read_text(encoding="utf-8"))
config["anneal_commit"] = _ANNEAL_PIN
config["anneal_source_commit"] = _ANNEAL_PIN


def _relative(value, label):
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise SystemExit(f"{label} must be a relative path inside the work tree")
    return path.as_posix()


for _label in ("results_dir", "anneal_dir", "source_tree"):
    _relative(config[_label], _label)

_schema = yaml.safe_load(Path("workflow/schemas/config.schema.yaml").read_text())
Draft202012Validator(_schema).validate(config)
_repro_schema = yaml.safe_load(Path("workflow/schemas/repro.schema.yaml").read_text())
_pairs = []
for _entry in config["repro_campaigns"]:
    _document = yaml.safe_load(Path(_entry["path"]).read_text())
    Draft202012Validator(_repro_schema).validate(_document)
    _executions = list(_document["campaigns"])
    _executions.extend(_document.get("cited_by_the_water_rows") or [])
    for _item in _executions:
        _pairs.append(
            {
                "campaign": _entry["name"],
                "execution": _item["id"],
                "handoff": _entry["handoff"],
                "path": _entry["path"],
            }
        )
config["campaign_pairs"] = _pairs


def _requested_profile():
    args = sys.argv
    for index, arg in enumerate(args):
        if arg == "--profile" and index + 1 < len(args):
            return args[index + 1]
        if arg.startswith("--profile="):
            return arg.split("=", 1)[1]
    return ""


_profile = _requested_profile().rstrip("/")
if _profile.endswith("profiles/elja") or _profile.endswith("profiles/terra"):
    require_slurm_plugin()

RESULTS = config["results_dir"]
ANNEAL = config["anneal_dir"]
FIG = f"{RESULTS}/figures"
EXP = f"{ANNEAL}/experiments"

SEEDS = int(config.get("cutest_seeds", 3))
SHARDS = int(config.get("cutest_shards", 1))
DIM_CAP = int(config.get("cutest_dim_cap", 50))
MAX_PROBLEMS = config.get("cutest_max_problems", None)
PER_PROBLEM_TIMEOUT = int(config.get("cutest_per_problem_timeout", 180))
MAX_TIMEOUTS_PER_TARGET = int(config.get("cutest_max_timeouts_per_target", 0))
N_EPOCHS = int(config.get("cutest_n_epochs", 30))
K_FIXED = int(config.get("cutest_k_fixed", 200))
FIGURE_DRIVERS = config.get(
    "cutest_figure_drivers",
    "classical,bayesian_mixing_sa,mcmc_sa_budgeted,mcmc_sa_sparse_budgeted,"
    "pt_sa_budgeted,bgsa,bgsa_auto",
)
SURROGATE_DIM = int(config.get("surrogate_dim_threshold", 0))
SURROGATE_K = int(config.get("surrogate_k", 4))
SURROGATE_DEGREE = int(config.get("surrogate_degree", 6))
SOTA_MANIFEST = config.get("sota_manifest", "config/toms_cutest_manifest.csv")
SOTA_SEEDS = int(config.get("sota_seeds", 3))
SOTA_SHARDS = int(config.get("sota_shards", 1))
SOTA_DIM_CAP = int(config.get("sota_dim_cap", 30))
SOTA_MAX_PROBLEMS = int(config.get("sota_max_problems", 60))
SOTA_BUDGET = int(config.get("sota_budget", 8000))
SOTA_METHODS = str(config.get("sota_methods", "portfolio,cma_es,classical"))
EXP_SAMPLES = int(config.get("exp_samples", 200_000))
EXP_SEEDS = int(config.get("exp_trajectory_seeds", 32))
TRAJ_CHECK = "--check" if config.get("trajectory_check", True) else ""
PY = f"PYTHONPATH={ANNEAL} python"


def _maybe(flag, value):
    return f"{flag} {value}" if value not in (None, "") else ""


def surface_con(wildcards):
    for cell in config["surfaces"]["cells"]:
        if cell["slab"] == wildcards.slab and cell["adsorbate"] == wildcards.adsorbate:
            return cell["con"]
    raise ValueError(f"no surface fixture for {wildcards.slab} {wildcards.adsorbate}")


def _config_path(path):
    candidate = Path(path)
    if not candidate.is_absolute():
        return candidate.as_posix()
    return candidate.resolve().relative_to(Path.cwd().resolve()).as_posix()


CONFIG_FILES = [_config_path(path) for path in workflow.configfiles]
CONFIG_ARGS = " ".join(f"--configfile {path}" for path in CONFIG_FILES)
# A gitignored overlay, when present, is last so it can open a local launch.
_LAUNCH_OVERLAY = Path("config/lj-run.yaml")
LAUNCH_CONFIG = (
    f"--configfile {_LAUNCH_OVERLAY.as_posix()}" if _LAUNCH_OVERLAY.is_file() else ""
)


def active_count(count):
    if config.get("campaign_smoke"):
        return 1
    return int(count)


def seed_values(first, count):
    start = int(first)
    return [str(start + offset) for offset in range(active_count(count))]


def index_values(count):
    return [f"{offset:04d}" for offset in range(active_count(count))]


def _alternation(values):
    return "|".join(str(value) for value in values)


LJ_SYSTEM_RE = _alternation(sorted(config["lj"]["systems"]))
LJ_PRESET_RE = _alternation(config["lj"]["presets"])
LJ_TRACE_PRESET_RE = _alternation(config["lj_trace"]["presets"])
LJ_TRACE_SYSTEM_RE = config["lj_trace"]["system"]
ENTROPY_T_SYSTEM_RE = _alternation(sorted(config["entropy_t"]["systems"]))
ENTROPY_T_PRESET_RE = _alternation(config["entropy_t"]["presets"])
ENTROPY_T_ARM_RE = _alternation(config["entropy_t"]["arms"])
MORSE_RHO_RE = _alternation(config["morse"]["rhos"])
MORSE_SIZE_RE = _alternation(config["morse"]["sizes"])
METAL_RE = _alternation(sorted(config["metals"]["systems"]))
SURFACE_SLAB_RE = _alternation(
    sorted({cell["slab"] for cell in config["surfaces"]["cells"]})
)
SURFACE_ADSORBATE_RE = _alternation(
    sorted({cell["adsorbate"] for cell in config["surfaces"]["cells"]})
)
MOLECULAR_RE = _alternation(sorted(config["molecular"]["systems"]))
COMPETITOR_RE = _alternation(
    [item["name"] for item in config["competitors"]["methods"]]
    + list(config["competitors"].get("v45_methods", []))
)
COMPETITOR_SYSTEM_RE = _alternation(
    list(config["competitors"]["systems"])
    + list(config["competitors"].get("v45_systems", []))
)
GOFEE_RE = _alternation(config["gofee"]["systems"])
ENTROPY_SYSTEM_RE = _alternation(sorted(config["entropy"]["systems"]))
ENTROPY_ARM_RE = _alternation(config["entropy"]["arms"])
ABLATION_MECHANISM_RE = _alternation(config["ablations"]["mechanisms"])
ABLATION_ARM_RE = _alternation(config["ablations"]["arms"])
ABLATION_SYSTEM_RE = _alternation(config["ablations"]["systems"])
ENSEMBLE_SYSTEM_RE = _alternation(config["ensemble"]["systems"])
ENSEMBLE_ARM_RE = _alternation(config["ensemble"]["arms"])
OCCUPANCY_RE = _alternation(config["occupancy"]["systems"])


def campaign_seal_paths():
    return [
        f"{RESULTS}/campaigns/{item['campaign']}/{item['execution']}/SHA256SUMS"
        for item in config["campaign_pairs"]
    ]


def lj_paper_paths():
    paths = []
    launch = set(config["lj"].get("launch_systems") or [])
    for system, block in config["lj"]["systems"].items():
        if system not in launch:
            continue
        for preset in config["lj"]["presets"]:
            for seed in seed_values(block["seed_first"], block["seed_count"]):
                paths.append(f"{RESULTS}/lj/{system}/{preset}/seed-{seed}/SHA256SUMS")
    return paths


def lj_seal_paths():
    paths = []
    for system, block in config["lj"]["systems"].items():
        for preset in config["lj"]["presets"]:
            for seed in seed_values(block["seed_first"], block["seed_count"]):
                paths.append(f"{RESULTS}/lj/{system}/{preset}/seed-{seed}/SHA256SUMS")
    return paths


def morse_seal_paths():
    paths = []
    first = config["morse"]["seed_first"]
    count = config["morse"]["seed_count"]
    for rho in config["morse"]["rhos"]:
        for size in config["morse"]["sizes"]:
            for seed in seed_values(first, count):
                paths.append(
                    f"{RESULTS}/morse/rho-{rho}/n{size}/seed-{seed}/SHA256SUMS"
                )
    return paths


def metal_seal_paths():
    paths = []
    first = config["metals"]["seed_first"]
    count = config["metals"]["seed_count"]
    for system in config["metals"]["systems"]:
        for seed in seed_values(first, count):
            paths.append(f"{RESULTS}/metals/{system}/seed-{seed}/SHA256SUMS")
    return paths


def surface_seal_paths():
    paths = []
    first = config["surfaces"]["seed_first"]
    count = config["surfaces"]["seed_count"]
    for cell in config["surfaces"]["cells"]:
        for seed in seed_values(first, count):
            paths.append(
                f"{RESULTS}/surfaces/{cell['slab']}/{cell['adsorbate']}/seed-{seed}/SHA256SUMS"
            )
    return paths


def water_campaign_output():
    """The paper water target. v7 repeated windows stay a separate legacy rule."""
    mode = config["molecular"].get("water_campaign", "independent")
    if mode == "independent":
        return f"{RESULTS}/molecular/h2o6/independent-summary.json"
    if mode == "v7":
        return f"{RESULTS}/molecular/h2o6/fair-summary.json"
    raise ValueError(f"water_campaign {mode} is not independent or v7")


def water_paper_paths():
    system = config["molecular"].get("paper_system", "h2o6")
    paths = []
    for kind in ("anneal", "crest"):
        for index in index_values(config["molecular"]["ensemble_count"]):
            paths.append(
                f"{RESULTS}/molecular/{system}/{kind}/ensemble-{index}/SHA256SUMS"
            )
    return paths


def molecular_seal_paths():
    paths = []
    count = config["molecular"]["ensemble_count"]
    for system in config["molecular"]["systems"]:
        for kind in ("anneal", "crest"):
            for index in index_values(count):
                paths.append(
                    f"{RESULTS}/molecular/{system}/{kind}/ensemble-{index}/SHA256SUMS"
                )
    return paths


def competitor_seal_paths():
    paths = []
    first = config["competitors"]["seed_first"]
    count = config["competitors"]["seed_count"]
    for method in config["competitors"]["methods"]:
        for system in config["competitors"]["systems"]:
            for seed in seed_values(first, count):
                paths.append(
                    f"{RESULTS}/competitors/{method['name']}/{system}/seed-{seed}/SHA256SUMS"
                )
    return paths


def gofee_seal_paths():
    paths = []
    for system in config["gofee"]["systems"]:
        for seed in seed_values(
            config["gofee"]["seed_first"], config["gofee"]["seed_count"]
        ):
            paths.append(f"{RESULTS}/gofee/{system}/seed-{seed}/SHA256SUMS")
    return paths


def entropy_seal_paths():
    paths = []
    for system, block in config["entropy"]["systems"].items():
        for preset in config["entropy"]["presets"]:
            for arm in config["entropy"]["arms"]:
                for seed in seed_values(block["seed_first"], block["seed_count"]):
                    paths.append(
                        f"{RESULTS}/entropy/{system}/{preset}/{arm}/seed-{seed}/SHA256SUMS"
                    )
    return paths


def ablation_seal_paths():
    paths = []
    for mechanism in config["ablations"]["mechanisms"]:
        for system in config["ablations"]["systems"]:
            for arm in config["ablations"]["arms"]:
                for index in index_values(config["ablations"]["index_count"]):
                    paths.append(
                        f"{RESULTS}/ablation/{mechanism}/{system}/{arm}/index-{index}/SHA256SUMS"
                    )
    return paths


def ensemble_seal_paths():
    paths = []
    for system in config["ensemble"]["systems"]:
        for arm in config["ensemble"]["arms"]:
            for index in index_values(config["ensemble"]["index_count"]):
                paths.append(
                    f"{RESULTS}/ensemble/{system}/{arm}/index-{index}/SHA256SUMS"
                )
    return paths


def occupancy_seal_paths():
    paths = []
    for system in config["occupancy"]["systems"]:
        for index in index_values(config["occupancy"]["index_count"]):
            paths.append(f"{RESULTS}/occupancy/{system}/index-{index}/SHA256SUMS")
    return paths


def lj_trace_seal_paths():
    spec = config["lj_trace"]
    return [
        f"{RESULTS}/lj-trace/{spec['system']}/{preset}/seed-{spec['seed']}/SHA256SUMS"
        for preset in spec["presets"]
    ]


def entropy_t_seal_paths():
    spec = config["entropy_t"]
    paths = []
    for system, block in spec["systems"].items():
        for preset in spec["presets"]:
            for arm in spec["arms"]:
                for seed in seed_values(block["seed_first"], block["seed_count"]):
                    paths.append(
                        f"{RESULTS}/entropy-t/{system}/{preset}/{arm}/seed-{seed}/SHA256SUMS"
                    )
    return paths


def entropy_t_diagnostic_path():
    return f"{RESULTS}/entropy-t/diagnostic/SHA256SUMS"


def paper_table_extra():
    # Smoke validates the graph. It does not launch the trace or the
    # entropy-temperature grid. The paper config does, and the figures
    # read those seals.
    if config.get("campaign_smoke"):
        return []
    return lj_trace_seal_paths() + [entropy_t_diagnostic_path()]


def paper_live_flags():
    if config.get("campaign_smoke"):
        return ""
    flags = []
    for path in lj_trace_seal_paths():
        flags.append(
            f"--lj-trace-status {Path(path).with_name('status.json').as_posix()}"
        )
    flags.append(
        f"--entropy-diagnostic {Path(entropy_t_diagnostic_path()).with_name('status.json').as_posix()}"
    )
    return " ".join(flags)


def search_targets():
    return (
        lj_seal_paths()
        + morse_seal_paths()
        + metal_seal_paths()
        + surface_seal_paths()
        + molecular_seal_paths()
        + competitor_seal_paths()
        + gofee_seal_paths()
        + entropy_seal_paths()
        + ablation_seal_paths()
        + ensemble_seal_paths()
        + occupancy_seal_paths()
        + lj_trace_seal_paths()
        + entropy_t_seal_paths()
        + [entropy_t_diagnostic_path()]
    )


def paper_committed_targets():
    return campaign_seal_paths() + [
        f"{RESULTS}/status/SHA256SUMS",
        f"{RESULTS}/gofee/summary/SHA256SUMS",
        f"{RESULTS}/entropy/summary/SHA256SUMS",
        f"{RESULTS}/inputs/entropy-t/SHA256SUMS",
        f"{RESULTS}/inputs/reference-minima/SHA256SUMS",
        f"{RESULTS}/inputs/lj150-budget/SHA256SUMS",
        f"{RESULTS}/inputs/gofee-equal-wall/SHA256SUMS",
        f"{RESULTS}/calibration/lj38-seal/SHA256SUMS",
        f"{RESULTS}/paper/SHA256SUMS",
        f"{RESULTS}/paper/MANIFEST.txt",
    ]


def algebraic_targets():
    return [
        f"{RESULTS}/proofs.txt",
        f"{RESULTS}/contracts.txt",
        f"{RESULTS}/repro_tests.txt",
        f"{RESULTS}/PROVENANCE.txt",
        f"{RESULTS}/d1_d7_derivations.txt",
        f"{RESULTS}/derivations.txt",
        f"{RESULTS}/tla.txt",
        f"{RESULTS}/exp1_underflow.csv",
        f"{RESULTS}/exp2_cancellation.csv",
        f"{RESULTS}/exp3_trajectory.csv",
        f"{RESULTS}/exp4_compensated.csv",
        f"{RESULTS}/trajectory_summary.txt",
        f"{RESULTS}/cutest_summary.csv",
        f"{RESULTS}/sota_full.csv",
        f"{RESULTS}/sota_summary.txt",
        f"{RESULTS}/sota_table.csv",
        f"{RESULTS}/sota_table.org",
        f"{RESULTS}/sota_table.tex",
        f"{FIG}/cutest_performance_profile.png",
        f"{FIG}/cutest_data_profile.png",
        f"{FIG}/cutest_pareto.png",
        f"{RESULTS}/MANIFEST.txt",
    ]


def manifest_inputs():
    seals = [
        f"{RESULTS}/status/SHA256SUMS",
        f"{RESULTS}/gofee/summary/SHA256SUMS",
        f"{RESULTS}/entropy/summary/SHA256SUMS",
        f"{RESULTS}/paper/SHA256SUMS",
        f"{RESULTS}/paper/MANIFEST.txt",
        f"{RESULTS}/campaigns/water-v7/water_v7_bootstrap/SHA256SUMS",
    ]
    return [
        path for path in algebraic_targets() if Path(path).name != "MANIFEST.txt"
    ] + seals


def provenance_inputs():
    return [
        f"{RESULTS}/campaigns/water-v7/water_v7_bootstrap/SHA256SUMS",
        f"{RESULTS}/gofee/summary/SHA256SUMS",
        f"{RESULTS}/entropy/summary/SHA256SUMS",
        f"{RESULTS}/paper/SHA256SUMS",
    ]
