# Water rule on 55f9bfcf

Parent commit `55f9bfcf132b703a00812d7ffdb1f8905b753013` is the base of this series.

This head is a descendant of that commit. The checkout keeps the parent tree, including `workflow/Snakefile` and `workflow/lj_csm/`, and adds the hexamer head-to-head beside it. The campaign entry is `workflow/Snakefile.water`. The parent Snakefile is unchanged.

`workflow/rules/molecular.smk` is the measured campaign: `water_hexamer`, `gfn2 good_turing`, seeds 0-31, three windows, one IRA acceptance distance. The measured anneal commit is `3b1bc3ad00b53efdfb0e1ba9ba1faa41f8750763`. It sits on `450d9135a80796989269ca8542f1b2069a3d3d93`. It becomes citable once it is pushed to develop.

The polish after CREST stops at the first accepted iterate inside the IRA gate and keeps the lowest-energy geometry that is already inside the gate.

The raw pair is anneal `wall_seconds` minus CREST `WALL`. The matched pair covers the same phases on both arms: cold start plus the search that produces the answer. Anneal's matched wall is `phase_before_wall_seconds - phase_reference_eval_seconds + wall_seconds`. CREST's matched wall is `WALL` minus the post-cap ensemble wall-time printed after `Total runtime for N optimizations`. Neither matched wall includes the final IRA assignment. The deposited-isomer reference evaluations stay in the anneal raw setup and out of the matched wall. Both pairs use the same bootstrap.

External tool paths in `config/water_h2h.yaml` are placeholders: CREST_BIN, ISOMER_DIR, XTB_ENGINE, LD_LIBRARY_PATH, LIBCREST, LIBTBLITE, and LIBIRA. `anneal_dir` and `source_tree` are the relative directory `anneal`. The water binary is `target/release/examples/water_hexamer`. `out_root` is `results/water-h2h-out`, relative to the working directory.
