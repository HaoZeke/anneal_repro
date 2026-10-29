# Encounter scoring

Nothing in this handoff was pushed. The anneal commits are local. The anneal_repro commits are local, on `bench/water-rule-split`. The repro head checks out as the same tree as `bdf7fefb42df1adbbdf9053a87b5d294a714d16e`.

`paper_controls` marks a hit only when some `outcome.improvements` row is at or below the reference plus `0.001`, and `force_to_hit` is that row's charged count. Orbit completion stores a better quench with `Ledger::record` and does not push a row. A minimum that exists only on the ledger was scored as a miss. The fix records every improving `Ledger::record`, orbit completion included, and builds the list scoring reads from those records. The charged count on a row is `Ledger::spent` at that call. Hop and basin count come from a search-loop push with the same energy bits, otherwise zero. `Ledger::replace_best` does not add a row. The cap is 512, the same cap as the old list.

## Anneal

Work tree `/tmp/anneal-v12`. Base `36086e988c5a71c156ffcbde152bf321a6f5ef25`. Eleven commits, each author and committer Rohit Goswami `<rgoswami@ieee.org>`, signature none (`git cat-file -p` has no `gpgsig` line, `%G?` is `N`), `git interpret-trailers --parse` empty. Each piece is one commit and under 300 insertions. The scoring change is the last commit and its own bundle.

- `3cf6d4e15a2c4794a50d612851af72575d1ca7e3`, tree `d97350e20abc5151634dc3ef7723f2347d3970b2`, parent `36086e988c5a71c156ffcbde152bf321a6f5ef25`. `test(ui): match this compiler and collapse the seat test`. 4 files, 46 insertions, 20 deletions.
- `ef05587d7d8dee2093b64d52ebf4500f84cf21a7`, tree `31d162ba23d6ddb6ae7655e9b383736af0b83dce`, parent `3cf6d4e15a2c4794a50d612851af72575d1ca7e3`. `fix(census): record a structural witness as one basin`. 2 files, 89 insertions, 1 deletion.
- `1d4dc2eaf1797d27c87487c1f7dd2a4ba2d900a2`, tree `c31d5713c181eec049d6b385459a8de69c4be09a`, parent `ef05587d7d8dee2093b64d52ebf4500f84cf21a7`. `fix(catalog): name the prism reoptimisation tolerance`. 1 file, 37 insertions, 1 deletion.
- `ea216b41c020b4f8727b451a146550c1c8a6a5b1`, tree `0f28d8d5306804bb0293a5c032dddf869edb4401`, parent `1d4dc2eaf1797d27c87487c1f7dd2a4ba2d900a2`. `fix(hop): keep a reoptimised answer on the ledger`. 2 files, 35 insertions.
- `a7b068760a53f137db3cdf66c1bc7dfcd7be1427`, tree `cc92e7bac4039ad4566845fc99745456f67286ca`, parent `ea216b41c020b4f8727b451a146550c1c8a6a5b1`. `fix(search): reoptimise the recorded geometry to the answer tolerance`. 1 file, 231 insertions, 6 deletions.
- `d40f9f8fd6632af69b30929c2227eb2416974a05`, tree `8bd83baa0f386eca07246f214d5f1c53fb05edee`, parent `a7b068760a53f137db3cdf66c1bc7dfcd7be1427`. `fix(water): pack the external start from the rigid template`. 1 file, 218 insertions, 20 deletions.
- `cfe6f72bae04263a6fb1fba6caf77bd6fc7c2b11`, tree `765487d2bf32df86b6def5fdff53850b3f91ab27`, parent `d40f9f8fd6632af69b30929c2227eb2416974a05`. `fix(water): hold stretched O-H bonds off the external polish`. 1 file, 147 insertions, 5 deletions.
- `cb1d8ece08be6636040f97bb095b36c682684839`, tree `4b5d827f966da9647ea71b075365a5af6b576b69`, parent `cfe6f72bae04263a6fb1fba6caf77bd6fc7c2b11`. `fix(water): polish an outside answer with CREST after LBFGS`. 1 file, 291 insertions, 6 deletions.
- `c4fcd7b8998003bf9daf5e8aafd069fc52573460`, tree `dd6fbecfa61146867ec58a02f95b9124d69e9542`, parent `cb1d8ece08be6636040f97bb095b36c682684839`. `fix(water): record the outside polish on the seed report`. 2 files, 293 insertions, 22 deletions. Adds `docs/newsfragments/+answer-polish-outside-gate.fixed.rst`.
- `dabee1cec3331bbf891ee18a76a8daad6b58897d`, tree `00b1e943cadc8c64255f07453ea6ec3131dfecdc`, parent `c4fcd7b8998003bf9daf5e8aafd069fc52573460`. `fix(water): keep a post-CREST geometry inside the IRA gate`. 3 files, 182 insertions, 26 deletions. Adds `docs/newsfragments/+crest-polish-stays-inside.fixed.rst`.
- `66f64a691a77335bc89ff20a100f3c010257855f`, tree `b42066c6f6fd4b14ccc6a3c2e7ce1bbacd8b7a49`, parent `dabee1cec3331bbf891ee18a76a8daad6b58897d`. `fix(hop): score every ledger improvement at its record`. 2 files, 193 insertions. Adds `docs/newsfragments/+orbit-encounter-is-scored.fixed.rst`.

`dabee1cec3331bbf891ee18a76a8daad6b58897d` is the pre-scoring tip. `git diff --stat 2f126af0410a822395a740f9a5a1700adb7984ac dabee1cec3331bbf891ee18a76a8daad6b58897d` is 6 files, 125 insertions, 75 deletions. `cargo +1.99.1 fmt --check` on `2f126af0410a822395a740f9a5a1700adb7984ac` and on `d8358f3ce5804d8cf5ca44e234e9a799bad81c49` fails only in `examples/water_hexamer.rs`. rustfmt of the `2f126af0` file is byte-identical to `examples/water_hexamer.rs` at `dabee1ce`. The historical file is 1764 lines and the formatted file is 1790. rustfmt of the `d8358f3c` file is byte-identical to the file at `c4fcd7b8`. That historical file is 1713 lines and the formatted file is 1739. The other three deltas are the packing-bank distance check collapsed to one `let` chain, `point.as_slice()?` in place of the `let Some` / `else return None` in `polish_recorded_answer_until`, and the three `tests/ui` stderr files (36 insertions, 10 deletions) blessed for rustc 1.99.1. The programs those fixtures reject are unchanged.

The regression is `methods::cluster_hopping::tests::orbit_completion_improvement_is_scored_at_its_record`. `gate.log` records it `ok` on `66f64a691a77335bc89ff20a100f3c010257855f`. `methods::cluster_search::tests::answer_polish_cannot_turn_a_hit_into_a_miss` is `ok` on `dabee1ce` and on `66f64a69`.

Each of the eleven commits was checked out detached in `/tmp/anneal-gate` and run, with `CC=gcc`, `CXX=g++`, `CARGO_TARGET_DIR=/tmp/anneal-gate-target`, `CARGO_BUILD_JOBS=4`, on CPUs 4–7:

```
cargo +1.99.1 fmt --check
cargo +1.99.1 clippy --offline --all-targets -- -D warnings
cargo +1.99.1 test --release --offline
```

`gate-tips.txt` lists `PASS` for every commit and `GATE_DONE fail=0`. `gate.log` is the full output. `cargo clippy --all-targets` does not build `water_hexamer`, because that example requires `rgpot-ex,featomic,bank-rpc`. On the final tip, `cargo +1.99.1 test --release --offline --example water_hexamer --features rgpot-ex,featomic,bank-rpc -- parsed_template_prepares_like_the_builtin` passed (`TEST_EXIT:0` in `/tmp/water-gate.log`). `cargo +1.99.1 clippy --release --offline --example water_hexamer --features rgpot-ex,featomic,bank-rpc -- -D warnings` fails `too_many_arguments` on `witnessed_good_turing` and `crest_then_library`. Those two signatures are the same on `2f126af0` and on `d8358f3c`.

The scored binary is `/tmp/lj-run/paper_controls`, sha256 `4e0539cd0f5ac82c8379e504595c76e952185825d05ca9acc516000956727ee0`, 3473240 bytes, mtime `2026-10-27T12:22:56.543608388Z`. Built with rustc 1.99.1 (`58cf8f9c3`, 2026-10-13). `ldd` shows no BLAS. The log `commit:` line is `git rev-parse HEAD` from `/tmp/anneal-v12`, which stayed `66f64a691a77335bc89ff20a100f3c010257855f`. That commit's tree is `b42066c6f6fd4b14ccc6a3c2e7ce1bbacd8b7a49`.

## anneal_repro

Work tree `/tmp/anneal-repro`, branch `bench/water-rule-split`. Parent of the first commit is `55f9bfcf132b703a00812d7ffdb1f8905b753013`. Eight commits, same author and committer, signature none, no trailers. `git diff --shortstat 55f9bfcf132b703a00812d7ffdb1f8905b753013 HEAD` is 13 files, 1574 insertions, no deletions. This tree is not a Rust crate. The cargo gates above are the anneal tips.

`58b45200e61dba6a49c0b25c8dd4d26c063f4620` has tree `d7c29f1781a8a51d5f8822f65fe2ef96e9d459ed`, the same tree as `20252863289518bf0e241130d952ab1026acd13f`. The head `d7b70bb172fc980990c1e531b8001d2067cf18fb` has tree `5a74a4d2b573080688aacd5e125f1ae6f5fc28ca`, the same tree as `bdf7fefb42df1adbbdf9053a87b5d294a714d16e`.

- `2a8503803418777c7fe382ec81b72af8d54bca4a`, tree `935a0f56fa6c186e7190fbb68349c1e156ec994a`, parent `55f9bfcf132b703a00812d7ffdb1f8905b753013`. `feat(workflow): pin the water hexamer campaign inputs`. 4 files, 168 insertions.
- `4e6d3ea68638104159212fff38129856a0a5325c`, tree `3fc9f1282f969b23505996ca949241af171e8735`, parent `2a8503803418777c7fe382ec81b72af8d54bca4a`. `feat(workflow): record the host and split a trajectory`. 2 files, 158 insertions.
- `581faadbe2f41e85fb799900137b0851c84f0e7a`, tree `ebb139973ef242101d1667664c900894bb023a69`, parent `4e6d3ea68638104159212fff38129856a0a5325c`. `feat(workflow): seal one water job directory`. 1 file, 172 insertions.
- `2ee45e149444ef8816fe9aa95dfc6b5f7689ebd2`, tree `95e7506987aa41a2da13c23c1b1e788a94d6a275`, parent `581faadbe2f41e85fb799900137b0851c84f0e7a`. `feat(workflow): launch one water window at one thread`. 1 file, 231 insertions.
- `3e50d66746f6668e47e4559def0f828f5d98824a`, tree `f471ae865f7fa85ba725a5075b89ecd1744b2920`, parent `2ee45e149444ef8816fe9aa95dfc6b5f7689ebd2`. `feat(workflow): score a raw water pair`. 1 file, 253 insertions.
- `f6d075a5781c53f408a7333ae1f009ab93b5f194`, tree `1a0117ada7f7f6c22e226f5d54d596e02d40ad7b`, parent `3e50d66746f6668e47e4559def0f828f5d98824a`. `feat(workflow): summarise a water window`. 1 file, 295 insertions.
- `58b45200e61dba6a49c0b25c8dd4d26c063f4620`, tree `d7c29f1781a8a51d5f8822f65fe2ef96e9d459ed`, parent `f6d075a5781c53f408a7333ae1f009ab93b5f194`. `feat(workflow): add the water hexamer snakemake entry`. 3 files, 158 insertions.
- `d7b70bb172fc980990c1e531b8001d2067cf18fb`, tree `5a74a4d2b573080688aacd5e125f1ae6f5fc28ca`, parent `58b45200e61dba6a49c0b25c8dd4d26c063f4620`. `feat(workflow): score a matched water wall beside the raw pair`. 4 files, 182 insertions, 43 deletions.

The full-history bundle named `anneal_repro__full__all.bundle` has sha256 `40395c21ce6548b2408bf254ecaddd81ab5d871f0f4660cf637fb0010ebc54eb` and no prerequisites. It is not copied here. `55f9bfcf132b703a00812d7ffdb1f8905b753013` is the parent the first repro bundle requires. The water campaign was not rerun.

## Bundles

`BUNDLES.txt` is the verify output and the sha256 of each file. Each anneal bundle contains one commit and requires the previous tip. The first requires `36086e988c5a71c156ffcbde152bf321a6f5ef25`. Each repro bundle contains one commit and requires the previous tip. The first requires `55f9bfcf132b703a00812d7ffdb1f8905b753013`. `git bundle verify` says each bundle is okay. Fetching them in order into an empty repository that already had the prerequisite reached `66f64a691a77335bc89ff20a100f3c010257855f` and `d7b70bb172fc980990c1e531b8001d2067cf18fb`. The fetched repro tree is `5a74a4d2b573080688aacd5e125f1ae6f5fc28ca`.

## Hardware

`hardware-start.json` mtime `2026-10-27T12:23:38Z`, before the LJ jobs. `hardware-end.json` mtime `2026-10-27T16:31:30Z`, after both LJ75 processes had exited. The two objects differ only in `phase` (`start` versus `end`). Intel Xeon family 6 model 207 stepping 2, vendor string `Intel(R) Xeon(R) Processor`, 8 cores, 1 thread per core, 1 socket, 2400 MHz, KVM, CPUs 0–7. MemTotal 49342768 kB. Ubuntu 24.04.5 LTS. Kernel `6.12.94+`. gcc is `gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`. gfortran and meson are absent. Default rustc is 1.83.0 (`90b35a623`, 2024-11-26) and default cargo is 1.83.0 (`5ffbef321`, 2024-10-29). The build compiler is rustc 1.99.1 (`58cf8f9c3`, 2026-10-13) and cargo 1.99.1 (`5f94df478`, 2026-08-27). BLAS is libblas3 `/usr/lib/x86_64-linux-gnu/blas/libblas.so.3.12.0`. There is no OpenBLAS library on this host. No `perf`. No `/usr/bin/time`.

## LJ block

`paper_controls <system> <arm>` with `PAPER_OUT` set per job. Thread caps `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`, `NUMEXPR_NUM_THREADS`, and `RAYON_NUM_THREADS` were 1. `taskset -c` pinned LJ38 recommended to CPU 0, LJ38 derived to CPU 1, LJ75 recommended to CPU 2, and LJ75 derived to CPU 3. The driver was started from `/tmp/anneal-v12`.

All four jobs started at `2026-10-27T12:25:03Z`. LJ38 derived exited 0 at `2026-10-27T12:31:52.146254782Z`. LJ38 recommended exited 0 at `2026-10-27T12:33:48.293719266Z`. LJ75 derived exited 0 at `2026-10-27T15:53:45.350351345Z`. LJ75 recommended exited 0 at `2026-10-27T16:18:30.430756781Z`. Stderr is empty. `lj/schedule.txt` is the launch record. Every log prints commit `66f64a691a77335bc89ff20a100f3c010257855f`. Config digests and the engine digest match the `2f126af0` logs in the v12 `lj/` directory.

Comparison is per seed against those logs, both the env-unset (`-off`) and `WATER_POLISH_EXTERNAL=1` (`-on`) copies. On the v12 logs, off and on match each other on `best`, `hit`, `force_count`, and `force_to_hit` for all four blocks. `within_tolerance` is `float(best) <= float(reference) + float(hit_tolerance)` using the printed header and the printed best. The median is `statistics.median` of `force_to_hit` over seeds with `hit: true`. An even count averages the two central values. CSVs are `lj/lj38-recommended.csv`, `lj/lj38-derived.csv`, `lj/lj75-recommended.csv`, and `lj/lj75-derived.csv`. `lj/compare.txt` is the count summary.

`force_count` is `400000` on every LJ38 seed and `4000000` on every LJ75 seed, in the new logs and in both v12 copies.

LJ38 recommended: 72 seeds, 72 hits, median `force_to_hit` 1814.5. The v12 off and on logs have 71 hits. `best` and `force_count` match both copies on every seed. The only `force_to_hit` or `hit` change is seed 2009: `force_count` 400000, `force_to_hit` 2557, `best` `-173.928427`, `hit` true, `wall_seconds` 7.331542. Both v12 copies have `force_to_hit` `-`, `hit` false, the same `best` and `force_count`. Off wall 7.405793, on wall 7.419971.

LJ38 derived: 72 seeds, 72 hits, median `force_to_hit` 1886.0. The v12 logs also have 72 hits. `best`, `force_count`, `hit`, and `force_to_hit` match both copies on every seed.

LJ75 recommended: 48 seeds, 38 hits, median `force_to_hit` 1214956.5. The v12 logs have 6 hits. Every seed whose printed best is within tolerance is `hit` true (38 of 38). `force_count` matches. `best` does not match the v12 logs on 13 seeds: 2001, 2003, 2005, 2006, 2008, 2012, 2014, 2017, 2019, 2027, 2029, 2043, 2046. The other 35 seeds print the same `best`. Seed 2023 prints `best` `-397.492331` in both; the v12 log has `hit` false and `force_to_hit` `-`, and this run has `hit` true and `force_to_hit` 759626, `wall_seconds` 267.836559 (v12 off wall 270.748264).

LJ75 derived: 48 seeds, 43 hits, median `force_to_hit` 1631324. The v12 logs have 3 hits. Every seed whose printed best is within tolerance is `hit` true (43 of 43). `force_count` matches. `best` does not match the v12 logs on 8 seeds: 2009, 2017, 2024, 2026, 2031, 2035, 2038, 2039. The other 40 seeds print the same `best`. Seed 2023 prints `best` `-397.492331` and `hit` true in both; v12 `force_to_hit` is 436985 and this run's is 2741704.

A separate binary of `2f126af0410a822395a740f9a5a1700adb7984ac` was built with the same `cargo +1.99.1 build --release --offline --example paper_controls` command. Release lto is off (`[profile.dist]` sets thin lto; `[profile.release]` does not). The example's seed loop gained an uncommitted skip so `PAPER_ONE_SEED=2001` ran only that seed. The library sources were the `2f126af0` tree. That binary is sha256 `b96eb5f61d040b5683e0abfd9917da2259776bb9766174fc36370e9a6d526ae4`, 3474960 bytes. LJ75 recommended seed 2001 printed `best` `-396.238512`, `hit` false, `force_count` 4000000, `force_to_hit` `-`, `wall_seconds` 280.908135. The same skip on a rebuild of `66f64a69` printed the same best, hit, force count, and force-to-hit. The campaign log for that seed is the same best. The v12 off and on logs for that seed print `best` `-397.492331`. This one seed was the only `2f126af0` rebuild. The other LJ75 seeds were not rebuilt from that commit.

The campaign binary does not contain the one-seed skip. `lj/seed2001-recommended-2f126af0.txt` and `lj/seed2001-recommended-66f64a69.txt` are those two single-seed logs.
