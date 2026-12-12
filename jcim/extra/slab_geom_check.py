"""Pair distances in the slab fixtures against the covalent call floor.

Reads the .con fixtures and the best_slab xyz written by slab_adsorption.
Cordero radii as in src/methods/cluster_hopping/moves.rs: Cu 1.32, H 0.31.
"""
import itertools, math, sys, pathlib
S = pathlib.Path(sys.argv[1])
R = {"Cu": 1.32, "H": 0.31}
def con(path):
    lines = path.read_text().splitlines()
    cell = [float(v) for v in lines[2].split()]
    ntypes = int(lines[6]); counts = [int(v) for v in lines[7].split()]
    atoms = []; i = 9
    for c in counts:
        sym = lines[i].strip(); i += 2
        for _ in range(c):
            p = lines[i].split(); atoms.append((sym, [float(v) for v in p[:3]], int(float(p[3])))); i += 1
    return cell, atoms
def mic(a, b, cell):
    d2 = 0.0
    for k in range(3):
        d = a[k] - b[k]
        if k < 2: d -= cell[k] * round(d / cell[k])
        d2 += d * d
    return math.sqrt(d2)
for name in ("cuh2_fcc_slab.con", "cuh2_fcc_slab_h6.con"):
    cell, atoms = con(S / "src/examples/fixtures" / name)
    for periodic in (False, True):
        best = {}
        for (sa, pa, _), (sb, pb, _) in itertools.combinations(atoms, 2):
            d = mic(pa, pb, cell) if periodic else math.dist(pa, pb)
            key = "-".join(sorted((sa, sb)))
            best[key] = min(best.get(key, 9e9), d)
        for key, d in sorted(best.items()):
            a, b = key.split("-")
            print(f"{name} periodic={periodic} min {key} = {d:.4f} A; covalent sum = {R[a]+R[b]:.2f} A; inside contact floor: {d <= R[a]+R[b]}")
