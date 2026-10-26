Reproduction record for the water rows, v4 through v7

This file and repro.yaml are the rule specification for HaoZeke/anneal_repro. They were written from the launchers and from the v4, v5, v6, and v7 handoffs. No search, no CREST process, and no bootstrap was started to produce them. Nothing in this directory was pushed.

A number in these rows comes from one campaign rule, then from the analysis rule that reads that campaign's files. The rule runs the whole campaign. A rule that runs one seed on an idle machine does not reproduce a wall, because the recorded walls were measured while up to eight jobs shared CPUs 0-7.

v4 anneal and v4 CREST are two executions, anneal first. v5 has the same shape. v6 is one execution with three arms on one scheduler. v7 window 1 is that v6 execution, not a second run. v7 windows 2 and 3 are two further executions of the same queue, one after the other. The bootstrap is an analysis rule. It reads the three windows and does not launch a search.

Machine and pins

Intel Xeon, family 6, model 207, 8 cores, 1 thread per core, 1 socket, 2400 MHz, KVM, CPUs 0-7. OpenBLAS is /usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblasp-r0.3.26.so. gcc and gfortran are 13.3.0. meson is 1.12.1. rustc and cargo are 1.99.1.

Every water and CREST process was pinned with taskset -c. The CPU is the first free id in 0, 1, 2, 3, 4, 5, 6, 7. It is not seed modulo 8. A launch waits while that CPU still has a live pid. A conflict is a later start on the same CPU strictly earlier than the previous end. Equal timestamps are disjoint. Thread caps are OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1, NUMEXPR_NUM_THREADS=1, and RAYON_NUM_THREADS=1. CREST adds -T 1.

Software, one copy for every water row

tblite 0.7.0, tag v0.7.0, commit fa8a4416e8fe093d0075bc10ac875494c2a449a9. The loader prints tblite_api_version 700. Library /tmp/h2h/tblite-prefix/lib/libtblite.so.0.7.0, 7588192 bytes, sha256 75ae1d12707103da5f4af620156435fbd7c0b0adb105bab29d156e13ab9b6845.

There is no standalone xtb binary on this path. The level is GFN2-xTB, method 3, through tblite. CREST's banner says "xTB calculation via tblite lib" and "GFN2-xTB level". Accuracy 0.01, Fermi temperature 300 K, max SCC cycles 500, charge 0. The loader also prints uhf 0, gas_phase 1, mixer_memory 250, a warm SCC cap of 100, hartree_eV 27.211386245988, and bohr_A 0.529177210903.

The loader source is rgpot_tblite.c, 13587 bytes, sha256 f354ce8aa2f1e6babda5f7c28eafa600b7ece4aecd4b75d6d444e02a1a7aaa82. The scored library is /tmp/h2h/tblite-prefix/lib/libxtb_engine.so, 26488 bytes, sha256 750f755b32fc73f37c0eaff5fa6b1f7aea69b330893f5b93ebf7910a2b70fd63. The example prints rgpot 3.0.2, commit 386c0342e008903472925ad78f8f32a91db51e14, and eindir 0.6.0, commit f3c42130bb389ba6cd6e4cfdc8b2e182f4a764e9.

CREST 3.0.2, commit af7eb9927e2b36e24b14055f9eba3bea5be0014e. The banner prints commit af7eb99. It was not forked. Binary /tmp/h2h/crest-build/crest, 109464 bytes, sha256 40713e2d961d13fd58a23bb5995f3677b4c274f51ce6860ab38ddf730198121f. libcrest.so, 21715360 bytes, sha256 0781808e15a83a8a3495ad870652e4ac91f9879ae4b99edde2dc0ce001994366. The patch is crest-tblite-link.patch, 29455 bytes, sha256 e7db353dc479b43f36b6ee7cbeee0f3049c49c72e28b7cbb3f30198cee7dbc07. `git apply --include='src/*'` applies the source hunks on that commit. The tblite caller folded into the patch is 1b35886239c0ab2a68d0d680c12a60b7c13d9f10. After the apply, the calculator sources match 6b9ba0c6383ef919bd089c78ef931816262b1b0a. The scored command does not pass -samerand and does not pass --input toml.

libira.so is /tmp/h2h/ira/lib/libira.so, 162208 bytes, sha256 2924205efff3133bb28e44e682740597916a371b0c1982da44aef024352bc929, commit 82f278c6cdf8abfafc7d2db85266207661ddaaa1, which requires 4bb1319042d22181a7d86e342f809c055122865f.

The example is crate 0.11.1, features rgpot-ex,featomic,bank-rpc,ira. The build line is `IRA_LIB_DIR=/tmp/h2h/ira/lib CARGO_TARGET_DIR=/tmp/anneal-target cargo build --release --offline --example water_hexamer --features rgpot-ex,featomic,bank-rpc,ira`. The scored command is `gfn2 good_turing`. There is no config file.

Inputs

The CREST start is /tmp/h2h/crest/water-gfn2-shared/water.xyz, 563 bytes, sha256 e03358ddb1c1f063a7f659ca78cbe62150775442aae2c5de2e757fdb41dcd647. Each run copies it to water.xyz in that run's directory. Anneal does not read this file.

The isomer directory is /tmp/h2h/isomers/gfn2, passed as WATER_ISOMER_DIR. The gate the binary prints is 0.784715 Å, half the minimum inter-reference IRA RMSD. The O-H wall is onset 1.15 Å and 200 eV/Å².

isomer | bytes | sha256 | CREST total energy Eh
prism | 1218 | 841cc5f8eb0a1648bde552996312586d5b80e7a84ad71763ceecee6176deffce | -30.4965068660
cage | 1218 | 79e72ba784ba0b979701a188e13c253c5ee34442c2988df48b3178248a9edd2c | -30.4963532466
book | 1218 | 2347249ce3cee5fe497a846157eda8b55dcc9e58885cd922563c3348baf38bc0 | -30.4939273972
cyclic-chair | 1218 | 1f836ceee2e5ce3c1c72449a9d295419c8da79a7fce35e48d57dd659cbc62976 | -30.4903855812

The rgpot reference energies are prism -829.852227565236 eV, cage -829.848047690514 eV, book -829.782037108920 eV, and cyclic-chair -829.685659003916 eV. The isomer sha256 values are the files at those paths. The campaign sha256.txt files recorded water.xyz and did not record the isomer files.

Shared environment

Set: RGPOT_XTB_ENGINE=/tmp/h2h/tblite-prefix/lib/libxtb_engine.so, WATER_ISOMER_DIR=/tmp/h2h/isomers/gfn2, TBLITE_BUILD=fa8a4416e8fe093d0075bc10ac875494c2a449a9, and the five thread caps above. Unset: PAPER_SMOKE, ASE_PYTHON, WATER_FORCE_BUDGET. With WATER_FORCE_BUDGET unset the example prints full_budget 4000. Anneal's library path is /tmp/h2h/tblite-prefix/lib:/tmp/h2h/ira/lib. CREST's is that path plus :/tmp/h2h/crest-build. Each anneal seed sets WATER_SEED_COUNT=1 and WATER_SEED_FIRST to that seed.

The default unseen-mass ceiling is one fifth, 0.2. The hatch is (n1+1)/(n+1), and Esty's upper bound uses ESTY_Z95 = 1.6448536269514722. Both comparisons are strict. The one-third ceiling exists only on the v6 and v7 opt-in arm, and only when WATER_WITNESS_TRIPLETON=1. That arm is post-hoc. v4 and v5 do not have the variable. CREST_ENGRAD_CAP=4000. The frame classifier sets WATER_FORCE_BUDGET=1 and is not part of CREST's wall.

v4 anneal

Rule water_v4_anneal. Launcher /tmp/h2h/water/run-v4.sh, sha256 d3dbefa7f28a68baac0b086ce467aa026c1baf2f758ed945189d624f39d55074. Invoke `bash /tmp/h2h/water/run-v4.sh`. Seeds 0 through 31. Window 2026-10-26T18:05:44Z to 2026-10-26T18:06:51Z. Output /tmp/h2h/water/v4/anneal. The meta clock is whole seconds, `date -u +%Y-%m-%dT%H:%M:%SZ`.

Anneal commit 1d445380dd74d70008813e4e79aab1eff7411deb, tree 23eaa8da66192449d0b451e33c4ad5f58c1c457f. Bundle sha256 9b48b5d67e097b22b9daf130fb3dd99525d9a77a28d0f1e78297c4f8c40c8e1d. Binary /tmp/anneal-target/release/examples/water_hexamer, 7273208 bytes, sha256 4dfba591fcc375e0892b226b1760e37221d694050cb2063a1f9cdc649223568c, mtime 2026-10-26 18:01:11Z.

Per seed, with WATER_GEOM_DIR=/tmp/h2h/water/v4/anneal/geom and PAPER_OUT=/tmp/h2h/water/v4/anneal/seed-$SEED.txt:

taskset -c $CPU /tmp/anneal-target/release/examples/water_hexamer gfn2 good_turing

Stdout is logs/seed-$SEED.log and stderr is logs/seed-$SEED.err. The table is h2h-water-v4/anneal-gfn2-good-turing.csv.

v4 CREST

Rule water_v4_crest. Launcher /tmp/h2h/water/run-crest-v4.sh, sha256 6d5bf9852ffef0f677c2b441a3e52d477230b1811e4ac9e670e90ac6dbb405d1. Invoke `bash /tmp/h2h/water/run-crest-v4.sh` after the anneal script returns. Runs 0 through 31. Window 2026-10-26T18:06:51Z to 2026-10-26T18:07:48Z. The two stamps share the second 18:06:51 because anneal writes its end stamp and then the CREST script starts. Output /tmp/h2h/water/v4/crest. The classifier is the v4 binary, sha256 4dfba591fcc375e0892b226b1760e37221d694050cb2063a1f9cdc649223568c.

In the run directory, after copying water.xyz:

t0=$(date +%s.%N)
taskset -c $CPU /tmp/h2h/crest-build/crest water.xyz -T 1
t1=$(date +%s.%N)
awk -v a="$t0" -v b="$t1" 'BEGIN { printf "WALL %.6f\n", b - a }'

Then `python3 /tmp/h2h/water/split_trj.py crest_dynamics.trj frames nframes.txt`. The classifier, on the same CPU and outside wall.txt, is `taskset -c $CPU /tmp/anneal-target/release/examples/water_hexamer gfn2 good_turing` with CREST_ENGRAD_CAP=4000, WATER_GOFEE_DIR set to the frames directory, WATER_FORCE_BUDGET=1, WATER_SEED_FIRST=0, WATER_SEED_COUNT=1, PAPER_OUT=score.txt, and WATER_GEOM_DIR unset. The table is h2h-water-v4/crest-cap4000.csv.

v5 anneal

Rule water_v5_anneal. Launcher /tmp/h2h/water/run-v5.sh, sha256 5dbe94114850635e29f51993c4ec5303376cfb37c5e2e0721b4eb91a6e96d780. The wrapper /tmp/h2h/water/run-both-v5.sh, sha256 ed0c27b9550cf4c7f459db479777f23aa32136fb6fbbd2dccff05f1350dedc24, runs this script and then the CREST script. Invoke `bash /tmp/h2h/water/run-both-v5.sh`. Seeds 0 through 31. Window 2026-10-26T19:41:26Z to 2026-10-26T19:42:32Z. Output /tmp/h2h/water/v5/anneal. Meta stamps are whole seconds.

Before either campaign, and not a scored seed, the wrapper runs `taskset -c 0 /tmp/h2h/water/profile/v5/phase loader 1 0.02`. That probe printed threads 1 and blas 1.

Anneal commit 33d553a50a6cdb4dbd7681ecb64528001e904b43, which also contains 01c9d10f9c829e23167d498f71d5fb8b72cf3357 and requires 1d445380dd74d70008813e4e79aab1eff7411deb. Tree acbb112c40213e4c3bb7356a64f2a4344c7d53b4. Bundle sha256 4af69b94d1c82e02d8a0e15a8c748c82cae9ff828cc3cbc9171e55eb394b52aa. Binary 7330184 bytes, sha256 f7003f85830df6e3d063fb70dd88d60994ff91b3fdb7f7f0307f99e68f2d1bb8, mtime 2026-10-26 19:09:39Z.

taskset -c $CPU /tmp/anneal-target/release/examples/water_hexamer gfn2 good_turing

WATER_GEOM_DIR=/tmp/h2h/water/v5/anneal/geom and PAPER_OUT=/tmp/h2h/water/v5/anneal/seed-$SEED.txt. The table is h2h-water-v5/anneal-gfn2-good-turing.csv.

v5 CREST

Rule water_v5_crest. Launcher /tmp/h2h/water/run-crest-v5.sh, sha256 c748db854fc40e199a3c590b4398b50a71ca65d707e499b210414d93ef0c9241. The wrapper calls it after run-v5.sh returns. Runs 0 through 31. Window 2026-10-26T19:42:32Z to 2026-10-26T19:43:29Z. Output /tmp/h2h/water/v5/crest. The classifier is the v5 binary, sha256 f7003f85830df6e3d063fb70dd88d60994ff91b3fdb7f7f0307f99e68f2d1bb8.

The crest line, the wall clock, split_trj.py, and the classifier environment are the v4 lines. The binary behind the classifier is the v5 binary. The table is h2h-water-v5/crest-cap4000.csv.

v6, which is also v7 window 1

Rule water_v6_window. Launcher /tmp/h2h/water/run-v6.sh, sha256 7b44bb36c1a193cc0e8e21e21f3b3f79bf51f0af8c09c4b1760b3a5f9d35fde6. Invoke `bash /tmp/h2h/water/run-v6.sh`. One queue of 96 jobs. For each seed from 0 through 31 the queue is the default anneal, then the CREST run of that index, then the opt-in anneal. Placement is the first free CPU. Window 2026-10-26T20:33:42Z to 2026-10-26T20:36:16Z. The first job starts at 2026-10-26T20:33:42.339643076Z and the last ends at 2026-10-26T20:36:15.441296452Z. Meta stamps are `date -u +%Y-%m-%dT%H:%M:%S.%NZ`. Output root /tmp/h2h/water/v6. v7 does not rerun this window. h2h-water-v7/window1-anneal-gfn2-good-turing.csv, window1-anneal-witness-tripleton.csv, and window1-crest-cap4000.csv are the v6 CSVs byte for byte.

This launcher also unsets WATER_WITNESS_TRIPLETON, WATER_GOFEE_DIR, and SOAP_CACHE_STATS at the start. The opt-in child sets WATER_WITNESS_TRIPLETON=1. The default child and the CREST child leave it unset.

Anneal commit 3381f5763f54a2eba142ac5d7eeed261bae57b28, parent 1332397be31a6c3590f1ad80030b1d0c7a5de1b7, requiring 33d553a50a6cdb4dbd7681ecb64528001e904b43. Tree 6a04394260ce3a593b1927efda8b0f708c6d1375. Bundle sha256 85eed2fcfede71522df1291a3ecfc480ebf5f65c6bf9587f7473546c63749eaf. Binary 7344648 bytes, sha256 963822955120cdf10df179450d4f79cbcb7d33319a02625a9663c1d1412fdb88, mtime 2026-10-26 20:32:24Z. The same binary, the same CREST stub, and the same tblite library are used for windows 2 and 3. Each window's campaign/sha256.txt records those hashes and the water.xyz hash.

Default and opt-in, with WATER_GEOM_DIR set to that arm's geom directory:

taskset -c $CPU /tmp/anneal-target/release/examples/water_hexamer gfn2 good_turing

The default ceiling printed in the log is max_unseen_mass 0.2. The opt-in log prints witness_tripleton_ceiling true and max_unseen_mass 0.3333333333333333. The opt-in arm is post-hoc. It is not the arm the v7 win uses.

CREST, in run-$INDEX, wall around the crest process only:

taskset -c $CPU /tmp/h2h/crest-build/crest water.xyz -T 1

Then split_trj.py, then the classifier on the same CPU with WATER_FORCE_BUDGET=1. The classifier time is not in wall.txt.

Tables: h2h-water-v6/anneal-gfn2-good-turing.csv, anneal-witness-tripleton.csv, and crest-cap4000.csv.

v7 window 2

Rule water_v7_window2. Launcher /tmp/h2h/water/run-v7-window.sh, sha256 daf862671210fdb3bbe8c6e8f6c1693bc28af6cb32a2490069eb725976c2739d. The script is run-v6.sh with the output root taken from the first argument. Invoke `bash /tmp/h2h/water/run-v7-window.sh /tmp/h2h/water/v7/w2`. Same queue, same pins, same binary hashes, same environment, same budgets. Window 2026-10-26T20:51:24Z to 2026-10-26T20:53:56Z. Jobs span 2026-10-26T20:51:24.331708532Z to 2026-10-26T20:53:56.750795279Z. Tables are window2-anneal-gfn2-good-turing.csv, window2-anneal-witness-tripleton.csv, and window2-crest-cap4000.csv in this directory.

v7 window 3

Rule water_v7_window3. Same launcher and the same command with the root /tmp/h2h/water/v7/w3. It starts after window 2's script returns. Window 2026-10-26T20:53:56Z to 2026-10-26T20:56:29Z. Jobs span 2026-10-26T20:53:56.922759599Z to 2026-10-26T20:56:29.127007341Z. The campaign stamps share the second 20:53:56. The jobs do not overlap. Tables are the window3 CSV files in this directory.

Analysis

Rule water_score, used on each anneal or CREST output root. Script /tmp/h2h/water/score_v4.py, sha256 f232b390af5d5af712bab120d7cda4a9d920f9b09fe5a37bd46ba3d596ef2910. split_trj.py sha256 72ec4aa96455ae053dbd263048fcfaabd7ebc32257f2cf2f820a97fb11c43c31.

python3 /tmp/h2h/water/score_v4.py anneal ROOT CSV
python3 /tmp/h2h/water/score_v4.py crest ROOT CSV

Wilson's z is 1.959963984540054. An even-count median is the average of the two central sorted values. For 32 values the lower hinge is the average of positions 8 and 9 and the upper hinge is the average of positions 24 and 25, counting from 1. An anneal hit is isomer_reason "inside gate" on the final geometry. Anneal ms/call is the median of (wall/calls)*1000. A CREST hit is a named isomer on an MD frame. CREST ms/call is the median wall divided by 4000. An empty optimized ensemble is not a hit.

score_v4.py's CREST parser keeps a gofee_geometry line only when the line contains isomer_rmsd_A. A line whose isomer_reason is "species-aware IRA match failed" has no RMSD, so the parser drops it. The published CSVs count every gofee_geometry line. frames_scored is 180. ira_match_failed is the count of that reason, not the count of "ERROR in libira_match" on stderr. The analysis rule has to do that count. The unmodified parser does not.

Bootstrap, v7 only

Rule water_v7_paired_bootstrap. Script /tmp/h2h/water/v7/analyze_v7.py, sha256 52a1255d88e3578fce28f8821ce02894a4a8dfa1bd92b994540ad543ad87fc3a. It reads the three windows. It does not launch a search. v4, v5, and the single v6 window have no bootstrap.

A pair is the default anneal wall minus the CREST wall of the same seed in the same window. The opt-in arm is not in the pair. The series order is window 1 seeds 0 through 31, then window 2, then window 3. Each replicate draws 96 values with replacement. The generator is Python random.Random, and each draw is randrange on the index. The statistic is the even-count median. The 95% interval is the Hyndman-Fan type 7 percentile of 100000 replicate medians, at 0.025 and at 0.975.

The primary generator seed is 20261026. The interval is -0.419388 s to -0.115226 s. None of the 100000 medians was zero or positive. That interval excludes zero, so the check counts as a win for the default arm.

A second generator, seed 20261027, resamples the 32 seeds and keeps all three window differences of each draw. Its interval is -1.3702875 s to -0.110777 s. 16 of 100000 medians were zero or positive. A third generator, seed 20261028, takes the middle of each seed's three differences and bootstraps those 32 values. Their median is -0.201908 s. The interval is -1.336706 s to -0.090014 s. 73 of 100000 medians were zero or positive.

The 60 pairs whose anneal run charged 4000, ordered by window then seed with the retired seeds left out, use generator seed 20261026 again. Their median is -0.0711585 s, the average of -0.073066 s and -0.069251 s. The interval is -0.114874 s to 0.012552 s. It contains zero. 3535 of 100000 medians were zero or positive. That subset does not count as a win. The same settings are under analysis.bootstrap in repro.yaml.

Lennard-Jones numbers cited by these rows

v5, v6, and v7 did not rerun LJ. The CSVs are the v4 files. lj38-recommended.csv sha256 43cdf6f829e371b8d91872c5a92aff2ba79a25c96f73a2081cfd438d3e5f9852. lj75-recommended.csv sha256 99c618767b378c80d4b8de64aeb3e29746ff59e4a95a522e04516ece00446289. Window 2026-10-26T16:21:55Z to 2026-10-26T16:33:20Z. The walls are not scored.

The launcher still on disk is /tmp/h2h/water/run-lj-v4.py, sha256 4396ea6d0a475b180ebee8eb94c626914ef1c935915f843a8c1196769ced5cef. The binary is /tmp/h2h/ljrunner-target/release/ljrunner, 3482856 bytes, sha256 d112768a8ea681abe4f381cfda5fff07f35fd3b1cbe7c2eddd45ed0347ef73fa, mtime 2026-10-26 16:21:32.430653205Z. That sha was not in the campaign sha256.txt. It is the file still at that path, and the mtime is before the window. The row names commit 1d445380dd74d70008813e4e79aab1eff7411deb and tree 23eaa8da66192449d0b451e33c4ad5f58c1c457f. Thread caps are the five variables set to 1.

LJ38, seeds 2000 through 2071, budget 400000, reference -173.928427, tolerance 0.001, preset recommended, config digest c1641fc1630d4d99d0d2d348a79c36ac67dcaaf495836a83c9c5a36dd2727782:

taskset -c $CPU /tmp/h2h/ljrunner-target/release/ljrunner 38 $SEED 400000 -173.928427 0.001 recommended

LJ75, seeds 2000 through 2047, budget 4000000, reference -397.492331, the same tolerance and preset, config digest 0e0217eefd28d081a16e8769ae79d3ad577e05a28dae2c5ee0bee8b66d9b2fce:

taskset -c $CPU /tmp/h2h/ljrunner-target/release/ljrunner 75 $SEED 4000000 -397.492331 0.001 recommended

The v4 narrative says the placement was seed modulo 8. The launcher that remains pins by batch index modulo 8, the LJ38 batch of 72 and then the LJ75 batch of 48, with eight workers. Those two statements are both in the record. The walls from that run are not a scored column.
