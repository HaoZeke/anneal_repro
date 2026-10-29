#!/usr/bin/env python3
"""Embed a sealed hd.dat with UMAP and write landscape.ld + fes.csv."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import umap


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
        # referee floors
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hd", type=Path, required=True)
    parser.add_argument("--seal", type=Path, required=True)
    parser.add_argument("--landscape", type=Path, required=True)
    parser.add_argument("--fes", type=Path, required=True)
    parser.add_argument("--method", type=Path, required=True)
    parser.add_argument("--landfold", type=Path, required=True)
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


if __name__ == "__main__":
    main()
