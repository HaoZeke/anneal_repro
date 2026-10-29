#!/usr/bin/env python3
"""Embed a sealed hd.dat with UMAP and write landscape.ld + fes.csv.

When the seal ships classes.dat (GFN2 O--O contact classes), verify its digest,
write isomer_classes.json with counts and centroids of the embedded map, and
leave free-energy colouring unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
import umap

# Same O--O contact rule as the GFN2 reference geometries (system_visuals /
# harvest_hexamer): 9 prism, 8 cage, 7 book; everything else is other.
OO_CONTACT_CUTOFF = 3.2
CONTACT_CLASS = {9: "prism", 8: "cage", 7: "book"}
CLASS_ORDER = ("prism", "cage", "book", "other")
ANNOTATE = ("prism", "cage", "book", "other")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_hd(path: Path) -> np.ndarray:
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        rows.append([float(x) for x in line.split()])
    if not rows:
        raise SystemExit(f"{path} holds no rows")
    return np.asarray(rows, float)


def classify_oo_contacts(X: np.ndarray) -> list[str]:
    """Label each O--O sorted-pair row by contact count at 3.2 Angstrom."""
    if X.ndim != 2 or X.shape[1] != 15:
        raise SystemExit(f"GFN2 O--O table must be N x 15, got {X.shape}")
    contacts = (X < OO_CONTACT_CUTOFF).sum(axis=1).astype(int)
    return [CONTACT_CLASS.get(int(c), "other") for c in contacts]


def load_classes(path: Path, n: int) -> list[str]:
    labels = [
        line.strip()
        for line in path.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if len(labels) != n:
        raise SystemExit(f"{path} has {len(labels)} labels, expected {n}")
    bad = [lab for lab in labels if lab not in CLASS_ORDER]
    if bad:
        raise SystemExit(f"{path} holds unknown class labels: {sorted(set(bad))[:5]}")
    return labels


def embed(X: np.ndarray) -> np.ndarray:
    nn = min(15, max(2, len(X) - 1))
    trials = [(nn, 0.5), (15, 0.9), (10, 0.9), (5, 0.99)]
    last = None
    for n_neighbors, min_dist in trials:
        emb = umap.UMAP(
            n_components=2,
            n_neighbors=min(n_neighbors, max(2, len(X) - 1)),
            min_dist=min_dist,
            metric="euclidean",
            random_state=0,
        ).fit_transform(X)
        med = np.median(emb, axis=0)
        centered = emb - med
        spread = float(np.median(np.linalg.norm(centered, axis=1)))
        if spread < 1e-15:
            continue
        coords = centered / spread
        last = coords
        from sklearn.decomposition import PCA

        uniq = len({(round(float(x), 5), round(float(y), 5)) for x, y in coords})
        pca = PCA(2).fit(coords)
        ev = pca.explained_variance_
        ratio = float(ev[1] / ev[0]) if ev[0] > 0 else 0.0
        hist, _, _ = np.histogram2d(coords[:, 0], coords[:, 1], bins=20)
        occ = float((hist > 0).sum()) / 400.0
        if uniq >= 100 and ratio >= 0.15 and occ >= 0.15:
            return coords
    if last is None:
        raise SystemExit("UMAP collapsed for every trial")
    return last


def write_landscape(path: Path, coords: np.ndarray) -> None:
    with path.open("w") as fh:
        for x, y in coords:
            fh.write(f"{x:.16g} {y:.16g}\n")


def run_fes(landfold: Path, landscape: Path, fes: Path) -> None:
    for nx in (48, 40, 32, 24):
        proc = subprocess.run(
            [
                str(landfold),
                "fes",
                "--input",
                str(landscape),
                "--csv",
                str(fes),
                "--kt",
                "0.2",
                "--nx",
                str(nx),
                "--ny",
                str(nx),
                "--blur",
                "1.2",
                "--fmax",
                "2.0",
                "--floor",
                "0.05",
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and fes.is_file() and fes.stat().st_size > 0:
            return
    raise SystemExit(f"fes failed for {landscape}")


def write_isomer_classes(
    path: Path,
    labels: list[str],
    coords: np.ndarray,
    contacts: np.ndarray,
) -> dict:
    labs = np.asarray(labels)
    counts = {name: int((labs == name).sum()) for name in CLASS_ORDER}
    centroids: dict[str, list[float]] = {}
    for name in CLASS_ORDER:
        sel = coords[labs == name]
        if len(sel) == 0:
            continue
        centroids[name] = [float(sel[:, 0].mean()), float(sel[:, 1].mean())]
    # Euclidean distance between contact-class centroids on the median-normalized
    # UMAP plane; reported to three decimals in the caption and SI.
    named = ("prism", "cage", "book")
    separations: dict[str, float] = {}
    for a in named:
        for b in named:
            if a < b and a in centroids and b in centroids:
                separations[f"{a}-{b}"] = round(
                    float(np.linalg.norm(np.asarray(centroids[a]) - np.asarray(centroids[b]))),
                    3,
                )
    contact_histogram = {
        str(int(k)): int(v)
        for k, v in sorted(Counter(int(c) for c in contacts).items())
    }
    other_contact_histogram = {
        str(int(k)): int(v)
        for k, v in sorted(
            Counter(int(c) for c, lab in zip(contacts, labels) if lab == "other").items()
        )
    }
    payload = {
        "criterion": (
            "oxygen-oxygen contact count at 3.2 Angstrom among the six oxygens "
            "of each landmark (same rule as the GFN2 reference geometries)"
        ),
        "cutoff_angstrom": OO_CONTACT_CUTOFF,
        "mapping": {
            "9": "prism",
            "8": "cage",
            "7": "book",
            "other": "any other contact count (ring=6 and under- or over-connected)",
        },
        "counts": counts,
        "contact_histogram": contact_histogram,
        "other_contact_histogram": other_contact_histogram,
        "centroids": centroids,
        "centroid_separations": separations,
        "centroid_separation_definition": (
            "Euclidean distance between class centroids on the median-distance-normalized "
            "UMAP plane of the sealed landscape.ld"
        ),
        "annotate": list(ANNOTATE),
        "labels": labels,
        "labels_sha256_source": "classes.dat",
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hd", type=Path, required=True)
    parser.add_argument("--seal", type=Path, required=True)
    parser.add_argument("--landscape", type=Path, required=True)
    parser.add_argument("--fes", type=Path, required=True)
    parser.add_argument("--method", type=Path, required=True)
    parser.add_argument("--landfold", type=Path, required=True)
    parser.add_argument(
        "--classes",
        type=Path,
        default=None,
        help="optional sealed classes.dat (one label per landmark row)",
    )
    parser.add_argument(
        "--isomer-classes",
        type=Path,
        default=None,
        help="optional output isomer_classes.json (centroids + counts)",
    )
    args = parser.parse_args()

    seal = json.loads(args.seal.read_text())
    got = sha256_file(args.hd)
    if got != seal["hd_sha256"]:
        raise SystemExit(f"{args.hd} sha256 {got} != seal {seal['hd_sha256']}")
    X = load_hd(args.hd)
    if len(X) != seal["rows"] or X.shape[1] != seal["dimension"]:
        raise SystemExit(
            f"{args.hd} shape {X.shape} != seal rows={seal['rows']} dim={seal['dimension']}"
        )
    coords = embed(X)
    args.landscape.parent.mkdir(parents=True, exist_ok=True)
    write_landscape(args.landscape, coords)
    run_fes(args.landfold, args.landscape, args.fes)
    args.method.write_text("umap_normalized_fps_full_visited\n")

    classes_path = args.classes
    if classes_path is None:
        candidate = args.hd.parent / "classes.dat"
        if candidate.is_file():
            classes_path = candidate
    if classes_path is not None:
        if "classes_sha256" not in seal:
            raise SystemExit(f"{args.seal} ships no classes_sha256 for {classes_path}")
        got_c = sha256_file(classes_path)
        if got_c != seal["classes_sha256"]:
            raise SystemExit(
                f"{classes_path} sha256 {got_c} != seal {seal['classes_sha256']}"
            )
        labels = load_classes(classes_path, len(X))
        expected = classify_oo_contacts(X)
        if labels != expected:
            raise SystemExit(
                f"{classes_path} does not match the sealed O--O contact rule on {args.hd}"
            )
        contacts = (X < OO_CONTACT_CUTOFF).sum(axis=1).astype(int)
        # Ship the sealed class column next to the drawn map for the figure script.
        classes_out = args.landscape.parent / "classes.dat"
        classes_out.write_text("\n".join(labels) + "\n")
        out = args.isomer_classes or (args.landscape.parent / "isomer_classes.json")
        payload = write_isomer_classes(out, labels, coords, contacts)
        print(
            "isomer_classes",
            out,
            "counts",
            payload["counts"],
            "separations",
            payload["centroid_separations"],
            "other_contacts",
            payload["other_contact_histogram"],
        )


if __name__ == "__main__":
    main()
