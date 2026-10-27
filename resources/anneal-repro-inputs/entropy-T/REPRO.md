# entropy_t_per_seed

Status: complete.

This folder is the input for the Snakemake rule `entropy_t_per_seed`. The rule reads the per-seed CSVs. It does not rerun the search. `v2/` is the current occupancy-temperature law. `v1/` is the mapping that the v2 report says was dropped. Both were already in the handoff store, so nothing was rerun.

## What was collected

`anneal-entropy-T/` and `anneal-entropy-T-v2/` each contain sixteen `per-seed-<preset>-<arm>-lj<N>.csv` files. Those files are copied here as `v1/` and `v2/`. The git bundles in those source directories were not copied. Each campaign's own `summary.json` is copied as `source-summary.json`. `aggregates-v1.json` and `aggregates-v2.json` are recomputed from the CSV rows in this folder.

Every row's `hit` flag agrees with `best <= reference + tol`. That check covered 1728 rows and found no disagreement. Call PAR-2 is the mean of `force_to_hit` on a hit and `2 * budget` on a miss. The median wall is `statistics.median` of `wall_seconds`. Wilson intervals use z = 1.959963984540054, centre `(p + z^2/(2n)) / (1 + z^2/n)`, margin `z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n)`, clamped to [0, 1].

Seeds in the files: LJ38 `2000-2071` (72 rows); LJ55, LJ75, and LJ98 `2000-2047` (48 rows). Budgets in the files: LJ38 `400000`, LJ55 `1000000`, LJ75 and LJ98 `4000000`. The tolerance column is `0.0001`. The reference column is `-173.928427`, `-279.24847`, `-397.492331`, and `-543.665361`.

## Current law, recomputed from v2

| cell | hits | call PAR-2 | median wall (s) | Wilson low | Wilson high |
| --- | --- | --- | --- | --- | --- |
| `derived-entropy-lj38` | 72/72 | 1479.791666666667 | 2.8592815 | 0.9493488274035422 | 1 |
| `derived-entropy-lj55` | 48/48 | 47931.77083333334 | 12.329274 | 0.9258998703338824 | 0.9999999999999999 |
| `derived-entropy-lj75` | 41/48 | 2600113.270833333 | 98.6686955 | 0.7283282347525372 | 0.9275175067339628 |
| `derived-entropy-lj98` | 46/48 | 1564436.333333333 | 163.433969 | 0.8602434412954456 | 0.9884981065106133 |
| `derived-fixed-lj38` | 72/72 | 1661.416666666667 | 2.8542185 | 0.9493488274035422 | 1 |
| `derived-fixed-lj55` | 48/48 | 37398.85416666666 | 11.6917345 | 0.9258998703338824 | 0.9999999999999999 |
| `derived-fixed-lj75` | 44/48 | 2141186.8125 | 95.93954600000001 | 0.8044669820963272 | 0.9671162431819081 |
| `derived-fixed-lj98` | 44/48 | 1694186.208333333 | 162.785916 | 0.8044669820963272 | 0.9671162431819081 |
| `recommended-entropy-lj38` | 72/72 | 1514.777777777778 | 3.0419395 | 0.9493488274035422 | 1 |
| `recommended-entropy-lj55` | 48/48 | 24189.3125 | 11.7466275 | 0.9258998703338824 | 0.9999999999999999 |
| `recommended-entropy-lj75` | 40/48 | 3019679.854166667 | 95.7472155 | 0.7042217159874441 | 0.9130448642351444 |
| `recommended-entropy-lj98` | 45/48 | 1898441.25 | 162.4073665 | 0.8316456194505365 | 0.9785167670916107 |
| `recommended-fixed-lj38` | 72/72 | 1514.777777777778 | 3.1900255 | 0.9493488274035422 | 1 |
| `recommended-fixed-lj55` | 48/48 | 25651.54166666667 | 11.917129 | 0.9258998703338824 | 0.9999999999999999 |
| `recommended-fixed-lj75` | 39/48 | 3158341 | 94.5149385 | 0.680601328507153 | 0.8980860904515235 |
| `recommended-fixed-lj98` | 45/48 | 1898441.25 | 158.8658755 | 0.8316456194505365 | 0.9785167670916107 |

On every fixed arm, the v1 and v2 call PAR-2 values are equal. The entropy arms are not. v1 recommended entropy LJ75 is 15/48 with call PAR-2 6020922.270833333. v2 recommended entropy LJ75 is 40/48 with call PAR-2 3019679.854166667. The full v1 table is in `aggregates-v1.json`.

## Recorded command

Both source reports give the same command, one library stream, one `StdRng`:

```
ljrunner N SEED BUDGET REFERENCE 0.0001 PRESET ARM
```

`PRESET` is `recommended` or `derived`. `ARM` is `fixed` or `entropy`. The v2 report names tip `28dba7d87c4ce239644dbbffcbbe8f81c4f9aeb6`, stream `77c4f21674d9285cf1bba0c4dcf6463f2c5383ea`, and required commit `afe320308ed5d223ceaaeb21507fb72ff2354d25`. The v1 report names tip `971589eb25db0715047cf22673a783ee7b3a7625` and stream `5d59155e45e36ddf4f92f5d77b21624a4d339b08`, on the same required commit. The v2 binary named in that report is sha256 `3975a57cda67847105a523b7592fa0452dfd7d7048d92d03b80ec811aa456647`, 2782480 bytes. The v1 binary named in that report is sha256 `e9a8c9eedd0046f71d721340057b63508f71024fb7ac92a4055a117d548395bd`, 2786336 bytes. Neither binary is in the handoff store. Bundle checksums, from the source `SHA256SUMS` files:

- `HaoZeke__anneal__library-stream-77c4f216.bundle` `9422d7bd8d33737af19eaefc32c59a4e3796ef5601ab384202f5fa5a369b322f`
- `HaoZeke__anneal__occupancy-temperature-28dba7d8.bundle` `60f0869dbe09b0c745f58697b140af2e202732efa4c3b5bc161abcffdebe8320`
- `HaoZeke__anneal__library-stream-5d59155e.bundle` `7f0618534d19d6bdda8b92d3e0d4d08f87080a0d44d6e32b6b15a87a1e6677c7`
- `HaoZeke__anneal__occupancy-temperature-971589eb.bundle` `a9bba0fab3b6f9cd86947daa3a5dc960bb35ccfdcd702b4b7ff9e02a4c670f0f`

Compiler line in both reports: `rustc 1.88.0 (6b00bc388 2025-06-23)`, LLVM 20.1.5. `RUSTFLAGS` unset. Cargo release defaults, `opt-level` 3, LTO off.

## Hardware of those runs

v2 report: Machine: 8 cores, Intel Xeon family 6 model 207 stepping 2, 1 thread per core, KVM, BogoMIPS 4800. Each process had `RAYON_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`. Eight processes via `xargs -P 8`. Campaign `2026-10-26T15:12:14Z` to `2026-10-26T18:29:54Z`, exit 0, 864/864 files, empty stderr.

v1 report: Machine: 8 cores, Intel Xeon family 6 model 207 stepping 2, 1 thread per core, KVM, BogoMIPS 4800. Each process had `RAYON_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`. Eight processes via `xargs -P 8`. Campaign `2026-10-26T11:18:20Z` to `2026-10-26T14:19:17Z`, exit 0, 864/864 JSON files, empty stderr.

Those runs are family 6 model 207. They were not repeated here.
