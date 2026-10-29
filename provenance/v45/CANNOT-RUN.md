# Cells that are pending or cannot run

A configured cell is either a status.json or a pending row below. Cannot-run rows have no hit, call count, wall, or PAR-2.

Pending configured cells: 303.
Pending Pt38 and Pt75 ASE minima hopping and AGOX cells: 240.

Sutton-Chen pin 789f19c8 is commit 789f19c87e53216ab31f854d1cc6157dce943faa of https://github.com/TheochemUI/rgpot. The potential file at that commit is CppCore/rgpot/SuttonChen/SuttonChenPot.cc. ASE minima hopping and AGOX for Pt38 and Pt75 are pending a separate thin bundle based on 739c3991ef253d06a954cfc1628a5190618e04c8 that adds the Sutton-Chen ASE bridge and those rules. This bundle does not add that bridge. The deposited reference-minima build is commit d9a1b24be6afd46ab4b904081ea77abb1d018bf3. resources/anneal-repro-inputs/reference-minima/build.sh requires its third argument, SC_ROOT, to be that commit. It compiles CppCore/rgpot/SuttonChen/SuttonChenPot.cc, SuttonChenScales.cc, nlist/MinimumImage.cpp, simd/exact_fma_hw.cc, simd/exp.cc, and src/sc_minima.cc, and links only the sc_minima binary. sc_minima main returns usage unless argc is 4: pt38, pt75, out_dir. relax() calls rgpot_sutton_chen_force in a loop of at most 20000 iterations and stops when the maximum absolute force is below 1e-8 or the step underflows. There is no seed argument and no force-call budget, so that binary cannot start a seeded search and cannot stop at 400000 or 4000000 calls.

## Pending

| Method | System | Cap | Seeds | Count | Mark |
| --- | --- | ---: | --- | ---: | --- |
| ase_mh | lj38 | 400000 | 2000-2040,2042-2071 | 71 | pending |
| agox | lj38 | 400000 | 2000-2071 | 72 | pending |
| ase_mh | lj98 | 4000000 | 2000-2047 | 48 | pending |
| agox | lj98 | 4000000 | 2000-2047 | 48 | pending |
| ase_mh | h2o6_pbe | 4000 | 0-31 | 32 | pending |
| agox | h2o6_pbe | 4000 | 0-31 | 32 | pending |
| ase_mh | Pt38 | 400000 | not configured in this bundle | 72 | pending |
| ase_mh | Pt75 | 4000000 | not configured in this bundle | 48 | pending |
| agox | Pt38 | 400000 | not configured in this bundle | 72 | pending |
| agox | Pt75 | 4000000 | not configured in this bundle | 48 | pending |

## Cannot run

| Method | Class | Cap | Seeds | Reason |
| --- | --- | ---: | ---: | --- |
| gmin | Pt38 | 400000 | 72 | Sutton-Chen pin 789f19c8 is commit 789f19c87e53216ab31f854d1cc6157dce943faa of https://github.com/TheochemUI/rgpot. The potential file at that commit is CppCore/rgpot/SuttonChen/SuttonChenPot.cc. The deposited reference-minima build is commit d9a1b24be6afd46ab4b904081ea77abb1d018bf3. resources/anneal-repro-inputs/reference-minima/build.sh requires its third argument, SC_ROOT, to be that commit. It compiles CppCore/rgpot/SuttonChen/SuttonChenPot.cc, SuttonChenScales.cc, nlist/MinimumImage.cpp, simd/exact_fma_hw.cc, simd/exp.cc, and src/sc_minima.cc, and links only the sc_minima binary. sc_minima main returns usage unless argc is 4: pt38, pt75, out_dir. relax() calls rgpot_sutton_chen_force in a loop of at most 20000 iterations and stops when the maximum absolute force is below 1e-8 or the step underflows. There is no seed argument and no force-call budget, so that binary cannot start a seeded search and cannot stop at 400000 or 4000000 calls. results/bin/GMIN is the OptBench Lennard-Jones binary (wales-27058). It has no Sutton-Chen, PBE, PET-MAD, or water potential. |
| gmin | Pt75 | 4000000 | 48 | Sutton-Chen pin 789f19c8 is commit 789f19c87e53216ab31f854d1cc6157dce943faa of https://github.com/TheochemUI/rgpot. The potential file at that commit is CppCore/rgpot/SuttonChen/SuttonChenPot.cc. The deposited reference-minima build is commit d9a1b24be6afd46ab4b904081ea77abb1d018bf3. resources/anneal-repro-inputs/reference-minima/build.sh requires its third argument, SC_ROOT, to be that commit. It compiles CppCore/rgpot/SuttonChen/SuttonChenPot.cc, SuttonChenScales.cc, nlist/MinimumImage.cpp, simd/exact_fma_hw.cc, simd/exp.cc, and src/sc_minima.cc, and links only the sc_minima binary. sc_minima main returns usage unless argc is 4: pt38, pt75, out_dir. relax() calls rgpot_sutton_chen_force in a loop of at most 20000 iterations and stops when the maximum absolute force is below 1e-8 or the step underflows. There is no seed argument and no force-call budget, so that binary cannot start a seeded search and cannot stop at 400000 or 4000000 calls. results/bin/GMIN is the OptBench Lennard-Jones binary (wales-27058). It has no Sutton-Chen, PBE, PET-MAD, or water potential. |
| gmin | PBE water hexamer | 4000 | 32 | results/bin/GMIN is the OptBench Lennard-Jones binary (wales-27058). It has no Sutton-Chen, PBE, PET-MAD, or water potential. |
| gmin | PET-MAD water hexamer | 4000 | 32 | results/bin/GMIN is the OptBench Lennard-Jones binary (wales-27058). It has no Sutton-Chen, PBE, PET-MAD, or water potential. |
| gmin | water heptamer |  |  | No water-heptamer potential, start geometry, reference minimum, or seed table is in this tree. anneal/examples/pt111_heptamer.rs is a Morse Pt(111) slab, not water. |
| ase_mh | water heptamer |  |  | No water-heptamer potential, start geometry, reference minimum, or seed table is in this tree. anneal/examples/pt111_heptamer.rs is a Morse Pt(111) slab, not water. |
| agox | water heptamer |  |  | No water-heptamer potential, start geometry, reference minimum, or seed table is in this tree. anneal/examples/pt111_heptamer.rs is a Morse Pt(111) slab, not water. |
