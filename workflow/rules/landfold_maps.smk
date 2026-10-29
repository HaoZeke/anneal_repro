import shutil
from pathlib import Path

# Landfold maps from sealed high-D tables (no lj_board re-run).
#
# Inputs live under resources/landfold_sealed/ with SEAL.json sha256 digests.
# Outputs match the sealed handoff paths under results/landfold_maps_v7/.
# GFN2 ships classes.dat (O-O contact labels) verified against SEAL.json.
#
# binaries.landfold is a PATH name. Install the pin with
# `pixi run build-landfold` (version, rev and source sha256 in repro.yaml).

configfile: "repro.yaml"

LANDFOLD_SEALED = Path("resources/landfold_sealed")
LANDFOLD_OUT = Path("results/landfold_maps_v7")

LANDFOLD_JOBS = [
    ("lj_csm/lj38/derived", "aggregate"),
    ("lj_csm/lj38/recommended", "aggregate"),
    ("lj_csm/lj55/derived", "aggregate"),
    ("lj_csm/lj55/recommended", "aggregate"),
    ("lj_csm/lj75/derived", "aggregate"),
    ("lj_csm/lj75/recommended", "aggregate"),
    ("lj_csm/lj98/derived", "representative"),
    ("lj_csm_c26/lj98/recommended", "representative"),
    ("gfn2/hexamer/water_v45b", "aggregate"),
    ("tip4p/hexamer/for_tip4p", "aggregate"),
]


def _landfold_bin():
    value = (config.get("binaries") or {}).get("landfold")
    if not value:
        raise ValueError("repro.yaml binaries.landfold is unset")
    if "/" in value or value.startswith("~"):
        raise ValueError(
            "binaries.landfold must be a PATH command name; "
            "install the pin with `pixi run build-landfold`"
        )
    resolved = shutil.which(value)
    if not resolved:
        raise ValueError(
            f"{value!r} is not on PATH; run `pixi run build-landfold` "
            "or activate the Pixi environment that provides it"
        )
    return resolved


rule landfold_maps_all:
    input:
        expand(
            str(LANDFOLD_OUT / "{job}" / "{kind}" / "landscape.ld"),
            zip,
            job=[j for j, _ in LANDFOLD_JOBS],
            kind=[k for _, k in LANDFOLD_JOBS],
        ),
        expand(
            str(LANDFOLD_OUT / "{job}" / "{kind}" / "fes.csv"),
            zip,
            job=[j for j, _ in LANDFOLD_JOBS],
            kind=[k for _, k in LANDFOLD_JOBS],
        ),


def _optional_classes(wildcards):
    path = LANDFOLD_SEALED / wildcards.job / wildcards.kind / "classes.dat"
    return str(path) if path.is_file() else []


rule landfold_map_from_sealed_hd:
    input:
        hd=str(LANDFOLD_SEALED / "{job}" / "{kind}" / "hd.dat"),
        seal=str(LANDFOLD_SEALED / "{job}" / "{kind}" / "SEAL.json"),
        classes=_optional_classes,
    output:
        landscape=str(LANDFOLD_OUT / "{job}" / "{kind}" / "landscape.ld"),
        fes=str(LANDFOLD_OUT / "{job}" / "{kind}" / "fes.csv"),
        method=str(LANDFOLD_OUT / "{job}" / "{kind}" / "method.txt"),
    params:
        landfold=lambda wildcards: _landfold_bin(),
        classes_arg=lambda wildcards, input: (
            f"--classes {input.classes} --isomer-classes "
            f"{LANDFOLD_OUT / wildcards.job / wildcards.kind / 'isomer_classes.json'}"
            if getattr(input, "classes", None)
            else ""
        ),
    shell:
        """
        set -euo pipefail
        mkdir -p $(dirname {output.landscape})
        python3 workflow/scripts/embed_sealed_landfold.py \
            --hd {input.hd} \
            --seal {input.seal} \
            --landscape {output.landscape} \
            --fes {output.fes} \
            --method {output.method} \
            --landfold {params.landfold} \
            {params.classes_arg}
        """
