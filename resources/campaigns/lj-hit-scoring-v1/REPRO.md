# LJ hit scoring, anneal 66f64a69

`lj_cell` stays on `36086e988c5a71c156ffcbde152bf321a6f5ef25`. This campaign
is `paper_controls` at `66f64a691a77335bc89ff20a100f3c010257855f`.

The source is `workflow/lj_hit_scoring/66f64a69.patch` applied to the
vendored pin, then `paper-one-seed.patch`. `PAPER_ONE_SEED` skips the other
seeds in the driver loop. The seed that runs is one `StdRng` search, the
same one a full block would run. Thread caps are
`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS`,
`NUMEXPR_NUM_THREADS`, and `RAYON_NUM_THREADS`, all `1`.

| Block | Seeds | Budget | Reference log |
| --- | --- | --- | --- |
| LJ38 recommended | 2000-2071 | 400000 | `resources/anneal-hit-scoring-v1/lj/lj38-recommended.txt` |
| LJ38 derived | 2000-2071 | 400000 | `resources/anneal-hit-scoring-v1/lj/lj38-derived.txt` |
| LJ75 recommended | 2000-2047 | 4000000 | `resources/anneal-hit-scoring-v1/lj/lj75-recommended.txt` |
| LJ75 derived | 2000-2047 | 4000000 | `resources/anneal-hit-scoring-v1/lj/lj75-derived.txt` |

The reference run's logs, which this run is compared to: LJ38 recommended 72/72,
median `force_to_hit` 1814.5; LJ38 derived 72/72, median 1886.0; LJ75
recommended 38/48, median 1214956.5; LJ75 derived 43/48, median 1631324.
The median is `statistics.median` of `force_to_hit` over hits.

The rule is `lj_hit_scoring`. Hardware is `hw.json` beside each seed and
`results/lj-hit-scoring/hardware.json` for the summary. The summary's
PAR-2 charges twice the budget on a miss.

This host's run used binary sha256
`d339e585ddf407c7ef2d41c97e8200cf04be084c91d6fe82b824e9fdc0965904`
(rustc 1.88.0, CPU model 173, hardware
`03c00a95136bbd5214f87f60db5709519d2cd728a6cbe1e33b4c10cf5c0f12ec`).
The reference run's binary is
`4e0539cd0f5ac82c8379e504595c76e952185825d05ca9acc516000956727ee0`
(rustc 1.99.1, CPU model 207). Every seed matches the reference run on `best`,
`force_count`, `force_to_hit`, and `hit`. No seed differs.

This block is `paper_controls`. `lj_cell` is `cluster_search::search`
with the preset relaxation. The two LJ75 derived numbers, 27107.045 on
200 seeds and 2342578.625 on 48 seeds, are those two drivers. The
relaxation closure is the field that opens the gap. `docs/PORT-STATUS.md`
has the field table and the eight-seed cross-check.

PAR-2 on that run: LJ38 recommended `43691/24` (1820.4583333333333),
LJ38 derived `66079/36` (1835.5277777777778), LJ75 recommended
`66055079/24` (2752294.9583333335), LJ75 derived `18740629/8`
(2342578.625). Against OptBench GMIN call PAR-2 58029.630 the LJ75
ratios are `47.42913160627309416471091291` (recommended) and
`40.36866381881118318348747011` (derived). Both are above 40, and both
are also above the svn call PAR-2 80459.495, so the under-half claim
fails for this 48-seed block. The 200-seed `lj_cell` figure 27107.045
against 58029.630 stays under half and keeps its own seal.

Water on this tip is `water_66`. `d40f9f8f` repacks `WATER_START_XYZ`,
so the independent sample was rerun. The default arm leaves
`WATER_POLISH_EXTERNAL` unset. The fair arm sets it, measures the polish
on a full search, and reruns the search in a fresh process with that cost
held inside 4000 calls. CREST's energy+gradient calls are charged there.
The paired CREST runs are the existing independent seals (51/96). Binary
`64579967def34252c36a1a2262e5cb26352bd6deac5edc8f09ff94dd4d978b0d`.
Default is 50/96: both 31, only anneal 19, only CREST 20, neither 26,
exact McNemar p 1.0, Newcombe 95% (−0.13677376874763675,
0.11645658719981747). Fair is 83/96 with max `force_count` 4000: both
42, only anneal 41, only CREST 9, neither 4, exact McNemar p
5.614100093254137e-06, Newcombe 95% (0.19838588484583589,
0.4523914446184444). Every best energy differs from the sealed
`36086e98` default, and 46 hits flip. Those sealed rows stay labelled
as the `36086e98` run.
