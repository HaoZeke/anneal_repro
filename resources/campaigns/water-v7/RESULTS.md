Water hexamer, shared GFN2 engine, v7

This row repeats the v6 window twice more and pools the paired walls. The code is the v6 tree. Commit 3381f5763f54a2eba142ac5d7eeed261bae57b28 and its parent 1332397be31a6c3590f1ad80030b1d0c7a5de1b7 were not changed. 33d553a5 is 1d445380 plus 01c9d10f and 33d553a5. The earlier rows stay in ../h2h-water, ../h2h-water-v2, ../h2h-water-v3, ../h2h-water-v4, ../h2h-water-v5, and ../h2h-water-v6. Nothing in this directory was pushed. IRA, CREST, and anneal were not pushed.

The default arm is `gfn2 good_turing` with the production unseen-mass ceiling of one fifth and WATER_FORCE_BUDGET unset, so the ceiling is 4000. The one-third ceiling is post-hoc. It is in each window because those jobs were run. It is not the arm this result uses. The paired test below is default anneal minus CREST.

Three windows, 96 jobs each, same binary, same pins, same 32 seeds. Window 1 is the v6 window, 2026-10-26T20:33:42Z to 2026-10-26T20:36:16Z, and it was not rerun. Window 2 is 2026-10-26T20:51:24Z to 2026-10-26T20:53:56Z. Window 3 is 2026-10-26T20:53:56Z to 2026-10-26T20:56:29Z. The campaign stamps of windows 2 and 3 share the second 20:53:56. The jobs do not. The last job of window 2 ends at 2026-10-26T20:53:56.750795279Z, and the first job of window 3 starts at 2026-10-26T20:53:56.922759599Z.

Result

There are 96 paired differences, default wall minus the CREST wall of the same seed in the same window. 73 are negative, none are zero, and 23 are positive. The median is -0.2252945 s. That is the average of the two central sorted differences: window 3 seed 15 at -0.236541 s, which is 12.718667 minus 12.955208, and window 2 seed 15 at -0.214048 s, which is 12.736753 minus 12.950801. Both of those anneal runs charged 4000.

The bootstrap draws 96 of those differences with replacement, 100000 times, and takes the even-count median each time. The generator is Python random.Random(20261026), and each draw is randrange on the index of the series ordered by window, then by seed 0 through 31. The 95% interval is the Hyndman-Fan type 7 percentile of those medians at 0.025 and at 0.975. It is -0.419388 s to -0.115226 s. The whole interval is below zero, so this check counts as a win for the default arm. A negative difference is a shorter default wall. None of the 100000 resampled medians was zero or positive. At six decimals the type 7 ends agree with the order statistics of the sorted replicate medians. The lower end equals the paired difference of window 3 seed 31, 12.712937 minus 13.132325, 4000 calls. The upper end equals the paired difference of window 2 seed 2, 12.902224 minus 13.017450, 4000 calls.

The same 32 seeds recur in every window, so the 96 pairs are three looks at those seeds. A second bootstrap resamples the 32 seeds, keeps all three window differences of each draw, and again takes the median of the 96. The generator is random.Random(20261027). The type 7 interval is -1.3702875 s to -0.110777 s. It is also entirely below zero. 16 of those 100000 medians were zero or positive. The upper end equals the window 2 seed 8 difference, another 4000-call pair. A third summary takes, for each seed, the middle of its three differences, and then the median of those 32 numbers. That median is -0.201908 s, the average of seed 28 at -0.210234 s and seed 3 at -0.193582 s. Bootstrapping those 32 values with random.Random(20261028) gives -1.336706 s to -0.090014 s, again entirely below zero. 73 of those 100000 medians were zero or positive. The win uses the first interval, the one on the 96 pairs. The other two stay below zero when the repeated seeds are kept together.

The differences of the six-decimal medians, one per window, are 0.209097 s, 0.179246 s, and 0.136589 s. Each of those medians is a 4000-call wall. The retired runs are short enough to fall below the median of the 32 walls, so they do not enter a difference of medians. The rule for this check is the median of the 96 paired differences, and the interval on that median.

Sorted, the 36 retired pairs are the 36 most negative differences. Every retired pair is more negative than every 4000-call pair. The least negative retired pair is window 3 seed 19 at -1.121133 s, 3713 calls. The most negative 4000-call pair is window 1 seed 2 at -0.501079 s. The two central values of the 96 therefore fall inside the 4000-call block, at its 12th and 13th positions, which is the -0.2252945 s above. Seeds 5 and 18 stay near +15 s and +31 s on every window and are the far right of that block. The upper end of the deciding interval, 0.115226 s below zero, is a thinner margin than the single-window 0.209097 s, and it is the bound this check asked for.

The median of the 60 pairs that charged 4000, taken alone, is -0.0711585 s, the average of window 1 seed 15 at -0.073066 s and window 3 seed 30 at -0.069251 s. 37 of those 60 are negative and 23 are positive, and those 23 are every positive pair in the set of 96. The same bootstrap, random.Random(20261026), on that series ordered by window then by seed, gives -0.114874 s to 0.012552 s. The interval contains zero. 3535 of the 100000 replicate medians were zero or positive. The lower end equals window 1 seed 0, 13.130221 minus 13.245095. That subset is the call-for-call comparison, and it does not count as a win. The win on the 96 pairs keeps the retired seeds in the sample. Those 36 pairs are what move the median from -0.0711585 s to -0.2252945 s. The seed-clustered interval and the per-seed-median interval above keep the retired seeds as well. They check the 96-pair statistic.

The one-third ceiling

The one-third ceiling cannot be derived from the Good-Turing bound, and it was not a fixed rule stated before these data. It is post-hoc.

A clean tripleton has three visits, no singleton, and no doubleton. The hatch is (0+1)/(3+1) = 1/4, and Esty's upper bound on that spectrum is 0, whatever the normal quantile is, because the singleton count is zero. The production ceiling is one fifth. It was already the ceiling before this water series. One quarter is not strictly below one fifth, so a clean tripleton does not retire. At four clean visits the hatch is exactly one fifth, and the comparison is strict, so that visit does not retire either. The fifth clean visit does. That is the formula applied to the ceiling that was already in the tree. It does not use seed 8, and it does not produce one third.

The hatch and the Esty bound are compared to a ceiling. They do not choose the ceiling. One third is a different coverage target. It is the least unit fraction strictly above one quarter, which is why a clean tripleton then retires and a clean doubleton, whose hatch is exactly one third, does not. That description was written after the traces had been read. Seed 8 reaches a clean tripleton at call 1676 and then sits on a hatch of one quarter through call 4000, and it is not the only full-budget run that does so. The one-third opt-in was picked from that hatch. It was not stated before these outcomes. The 5/20 rate at which a later species reopened a clean tripleton is not the threshold either. A wider ceiling would retire more, which is the wrong direction for a bound that has not cleared.

The opt-in flag stays off unless WATER_WITNESS_TRIPLETON=1. On these windows the default logs print witness_tripleton_ceiling false and, where a trace exists, max_unseen_mass 0.2. The opt-in logs print true and 0.3333333333333333. The hit set is the same 23 seeds on every window and on both arms. The opt-in prism count is 9 because seed 27 stops on the cage. That search behaviour is the v6 behaviour, repeated. The rows below label it post-hoc.

How the tables are read

The median of an even count is the average of the two central sorted values. The IQR uses the same rule on each half: for 32 values the lower hinge is the average of sorted positions 8 and 9, and the upper hinge is the average of positions 24 and 25, counting from 1. A hit on anneal is isomer_reason "inside gate" on the final geometry. first_hit is a separate column. Anneal ms/call is the median of the 32 values of (wall/calls)*1000. CREST ms/call is the median wall divided by 4000, because every CREST run charges 4000. Where an average of two six-decimal records ends in 5, the table shows the six-decimal print of that average and the sentence gives the extra digit. Wilson intervals use z = 1.959963984540054. The default Wilson interval is (0.546254905741, 0.844354195023) on every window, from 23/32. CPU counts are decreasing count, then increasing CPU number.

Window 1

2026-10-26T20:33:42Z to 2026-10-26T20:36:16Z. This is the v6 window. All 96 exits are 0. The merged schedule has 0 overlaps, and each kind's own schedule has 0 overlaps.

code | success | Wilson 95% | median wall s | IQR s | ms/call | ceiling
anneal 3381f576 good_turing, default ceiling | 23/32, 10 prism finals | (0.546254905741, 0.844354195023) | 12.802155 | 5.045494 | 3.219256 | 4000, 12 retired
anneal 3381f576 one-third ceiling, post-hoc | 23/32, 9 prism finals | (0.546254905741, 0.844354195023) | 10.140079 | 8.424634 | 3.210240 | 4000, 20 retired
CREST v3.0.2 plus crest-tblite-link.patch, cap 4000 | 5/32, 2 prism frames on 2 runs | (0.068644202825, 0.317541495975) | 13.011252 | 0.140450 | 3.252813 | 4000 on every run

The default median is the average of seed 4 at 12.782289 s and seed 8 at 12.822021 s, both 4000 calls. The hinges are seed 17 at 6.782079 s (2117 calls) and seed 7 at 9.125353 s (2884 calls), then seed 14 at 12.994137 s and seed 30 at 13.004283 s, both 4000 calls. The hinge averages are 7.953716 s and 12.999210 s, so the IQR is 5.045494 s. The ms/call median is 3.219256, the average of seed 28 at 3.20856425 and seed 25 at 3.2299485, both 4000 calls. The sum of walls is 380.531925 s. The minimum is 1.092764 s on seed 1. The maximum is 44.230171 s on seed 18. Sum of tblite_refused is 29. Sum of tblite_cold_retries is 15. CPU counts are 7, 5, 5, 4, 4, 4, 2, and 1 on CPUs 6, 0, 1, 3, 4, 7, 2, and 5.

The post-hoc median is the six-decimal print of the average of seed 11 at 9.483874 s (2906 calls) and seed 3 at 10.796283 s (3358 calls). That average is 10.1400785 s. The hinges are seed 23 at 4.065151 s (1285 calls) and seed 13 at 4.985463 s (1559 calls), then seed 29 at 12.929293 s and seed 10 at 12.970589 s, both 4000 calls. The hinge averages are 4.525307 s and 12.949941 s, and the IQR is 8.424634 s. The ms/call median is 3.210240, the six-decimal print of the average of seed 21 at 3.2099545 (4000 calls) and seed 24 at 3.210524864 (2212 calls). The sum of walls is 317.288801 s. The minimum is 0.898093 s on seed 1. The maximum is 39.477881 s on seed 18. Refused 29, cold 13. CPU counts are 7, 4, 4, 4, 4, 3, 3, and 3 on CPUs 2, 0, 3, 5, 7, 1, 4, and 6.

CREST's median is the six-decimal print of the average of run 22 at 13.008880 s and run 17 at 13.013625 s. That average is 13.0112525 s. The hinges are run 12 at 12.961495 s and run 1 at 12.975637 s, then run 19 at 13.088741 s and run 8 at 13.129291 s. The hinge averages are 12.968566 s and 13.109016 s, and the IQR is 0.140450 s. ms/call is 3.252813. The sum of wall.txt is 417.230405 s. The minimum is run 21 at 12.768990 s. The maximum is run 2 at 13.425315 s. CPU counts are 6, 5, 5, 5, 4, 3, 2, and 2 on CPUs 4, 3, 5, 7, 0, 2, 1, and 6.

The difference of the six-decimal medians is 0.209097 s (13.011252 minus 12.802155). The ratio of those medians is 0.983930. The median of the 32 paired differences is -0.293772 s, the average of seed 8 at -0.307270 s and seed 4 at -0.280274 s. 24 pairs are negative and 8 are positive.

Five CREST runs have a frame inside the gate.

run 0, wall 13.245095 s, cyclic-chair, RMSD 0.780973 Å, f0051.xyz, and cage, RMSD 0.784408 Å, f0155.xyz
run 4, wall 13.062563 s, book, RMSD 0.759110 Å, f0153.xyz
run 10, wall 13.019845 s, prism, RMSD 0.752181 Å, f0042.xyz
run 15, wall 12.848259 s, prism, RMSD 0.642130 Å, f0119.xyz
run 21, wall 12.768990 s, cyclic-chair, RMSD 0.768888 Å, f0084.xyz

Run 21 has eleven frames with no RMSD because the species-aware IRA match failed: f0038.xyz through f0048.xyz. They are misses. frames_scored is 180 on every run, and ira_match_failed is 11 on run 21 and 0 on the rest.

seed | default_s | calls | crest_s | default minus crest
 0 | 13.130221 | 4000 | 13.245095 | -0.114874
 1 |  1.092764 |  362 | 12.975637 | -11.882873
 2 | 12.924236 | 4000 | 13.425315 |  -0.501079
 3 | 12.946451 | 4000 | 13.006554 |  -0.060103
 4 | 12.782289 | 4000 | 13.062563 |  -0.280274
 5 | 28.049060 | 4000 | 13.217684 |  14.831376
 6 |  3.108431 |  989 | 13.088595 |  -9.980164
 7 |  9.125353 | 2884 | 13.278668 |  -4.153315
 8 | 12.822021 | 4000 | 13.129291 |  -0.307270
 9 | 11.718947 | 2992 | 13.055653 |  -1.336706
10 | 13.034724 | 4000 | 13.019845 |   0.014879
11 |  9.599733 | 2959 | 12.934345 |  -3.334612
12 |  2.326983 |  748 | 12.961495 | -10.634512
13 | 12.634873 | 4000 | 13.005066 |  -0.370193
14 | 12.994137 | 4000 | 12.829579 |   0.164558
15 | 12.775193 | 4000 | 12.848259 |  -0.073066
16 |  2.848446 |  922 | 12.921336 | -10.072890
17 |  6.782079 | 2117 | 13.013625 |  -6.231546
18 | 44.230171 | 4000 | 12.997544 |  31.232627
19 | 11.684872 | 3713 | 13.088741 |  -1.403869
20 |  5.330907 | 1690 | 13.167012 |  -7.836105
21 | 13.023796 | 4000 | 12.768990 |   0.254806
22 | 13.993334 | 4000 | 13.008880 |   0.984454
23 | 13.115246 | 4000 | 13.058799 |   0.056447
24 | 12.748659 | 4000 | 13.140948 |  -0.392289
25 | 12.919794 | 4000 | 12.850256 |   0.069538
26 |  6.030651 | 1891 | 12.925355 |  -6.894704
27 |  5.026821 | 1595 | 12.986721 |  -7.959900
28 | 12.834257 | 4000 | 13.078826 |  -0.244569
29 | 12.930377 | 4000 | 13.004343 |  -0.073966
30 | 13.004283 | 4000 | 13.134825 |  -0.130542
31 | 12.962816 | 4000 | 13.000560 |  -0.037744

Window 2

2026-10-26T20:51:24Z to 2026-10-26T20:53:56Z. All 96 exits are 0. The merged schedule has 0 overlaps, and each kind's own schedule has 0 overlaps.

code | success | Wilson 95% | median wall s | IQR s | ms/call | ceiling
anneal 3381f576 good_turing, default ceiling | 23/32, 10 prism finals | (0.546254905741, 0.844354195023) | 12.835974 | 5.077644 | 3.223728 | 4000, 12 retired
anneal 3381f576 one-third ceiling, post-hoc | 23/32, 9 prism finals | (0.546254905741, 0.844354195023) | 10.153392 | 8.563294 | 3.202418 | 4000, 20 retired
CREST v3.0.2 plus crest-tblite-link.patch, cap 4000 | 6/32, 5 prism frames on 4 runs | (0.088895446896, 0.353091552014) | 13.015220 | 0.167523 | 3.253805 | 4000 on every run

The default median's two central walls are seed 31 at 12.823497 s and seed 3 at 12.848452 s, both 4000 calls. Their average is 12.8359745 s, and the six-decimal print is 12.835974 s. The hinges are seed 17 at 6.745588 s (2117 calls) and seed 7 at 9.174758 s (2884 calls), then seed 4 at 13.035997 s and seed 10 at 13.039637 s, both 4000 calls. The hinge averages are 7.960173 s and 13.037817 s, so the IQR is 5.077644 s. The ms/call median is 3.223728, the six-decimal print of the average of seed 8 at 3.22189925 and seed 2 at 3.225556, both 4000 calls. That average is 3.223727625. The sum of walls is 381.337674 s. The minimum is 1.088774 s on seed 1. The maximum is 44.225558 s on seed 18. Refused 29, cold 15. CPU counts are 8, 5, 4, 3, 3, 3, 3, and 3 on CPUs 6, 7, 3, 0, 1, 2, 4, and 5.

The post-hoc median's two central walls are seed 11 at 9.420281 s (2906 calls) and seed 3 at 10.886504 s (3358 calls). Their average is 10.1533925 s, and the six-decimal print is 10.153392 s. The hinges are seed 23 at 4.007319 s (1285 calls) and seed 13 at 4.843655 s (1559 calls), then seed 0 at 12.972937 s and seed 4 at 13.004626 s, both 4000 calls. The lower hinge average is 4.425487 s. The upper hinge average is 12.9887815 s, and its six-decimal print is 12.988781 s. The IQR average is 8.5632945 s, and its six-decimal print is 8.563294 s. The ms/call median is 3.202418, the six-decimal print of the average of seed 26 at 3.198811344 (1622 calls) and seed 30 at 3.206025 (4000 calls). That average is 3.202418172. The sum of walls is 317.610272 s. The minimum is 0.910759 s on seed 1. The maximum is 39.511123 s on seed 18. Refused 29, cold 13. CPU counts are 7, 5, 5, 4, 3, 3, 3, and 2 on CPUs 1, 2, 5, 7, 0, 3, 4, and 6.

CREST's median is the average of run 18 at 13.012990 s and run 2 at 13.017450 s, which is 13.015220 s. The lower hinge is the average of run 9 at 12.901453 s and run 30 at 12.908838 s, which is 12.9051455 s and prints as 12.905145 s. The upper hinge is the average of run 12 at 13.072278 s and run 0 at 13.073059 s, which is 13.0726685 s and prints as 13.072669 s. The IQR is 0.167523 s. ms/call is 3.253805. The sum of wall.txt is 415.791924 s. The minimum is run 14 at 12.666261 s. The maximum is run 28 at 13.321215 s. CPU counts are 7, 6, 5, 4, 3, 3, 2, and 2 on CPUs 0, 1, 5, 3, 4, 6, 2, and 7.

The difference of the six-decimal medians is 0.179246 s (13.015220 minus 12.835974). The median of the 32 paired differences is -0.119956 s, the average of seed 23 at -0.124686 s and seed 2 at -0.115226 s. 23 pairs are negative and 9 are positive.

Six CREST runs have a frame inside the gate. Run 31 has two prism frames, so the prism-frame count is 5 on 4 runs.

run 9, wall 12.901453 s, prism, RMSD 0.738833 Å, f0124.xyz
run 14, wall 12.666261 s, prism, RMSD 0.718968 Å, f0129.xyz
run 20, wall 13.062104 s, prism, RMSD 0.568443 Å, f0067.xyz
run 21, wall 12.948465 s, book, RMSD 0.723478 Å, f0154.xyz
run 22, wall 13.024887 s, book, RMSD 0.782827 Å, f0102.xyz
run 31, wall 12.860801 s, prism, RMSD 0.774341 Å, f0075.xyz, and prism, RMSD 0.769184 Å, f0089.xyz

IRA failures, all misses: run 9 has f0046.xyz, f0047.xyz, and f0048.xyz. Run 13 has f0035.xyz and f0036.xyz, and no inside frame. Run 14 has f0030.xyz through f0048.xyz, nineteen frames. Run 24 has f0138.xyz, f0141.xyz, and f0143.xyz, and no inside frame. frames_scored is 180 on every run.

seed | default_s | calls | crest_s | default minus crest
 0 | 12.995640 | 4000 | 13.073059 |  -0.077419
 1 |  1.088774 |  362 | 13.177356 | -12.088582
 2 | 12.902224 | 4000 | 13.017450 |  -0.115226
 3 | 12.848452 | 4000 | 13.121652 |  -0.273200
 4 | 13.035997 | 4000 | 13.050293 |  -0.014296
 5 | 28.071331 | 4000 | 12.947089 |  15.124242
 6 |  3.120153 |  989 | 13.021737 |  -9.901584
 7 |  9.174758 | 2884 | 13.003891 |  -3.829133
 8 | 12.887597 | 4000 | 12.998374 |  -0.110777
 9 | 11.594363 | 2992 | 12.901453 |  -1.307090
10 | 13.039637 | 4000 | 13.019992 |   0.019645
11 |  9.643935 | 2959 | 12.888873 |  -3.244938
12 |  2.328126 |  748 | 13.072278 | -10.744152
13 | 12.733474 | 4000 | 12.781871 |  -0.048397
14 | 13.095302 | 4000 | 12.666261 |   0.429041
15 | 12.736753 | 4000 | 12.950801 |  -0.214048
16 |  2.872783 |  922 | 13.109719 | -10.236936
17 |  6.745588 | 2117 | 13.271181 |  -6.525593
18 | 44.225558 | 4000 | 13.012990 |  31.212568
19 | 11.734881 | 3713 | 13.043253 |  -1.308372
20 |  5.481043 | 1690 | 13.062104 |  -7.581061
21 | 13.010873 | 4000 | 12.948465 |   0.062408
22 | 14.042446 | 4000 | 13.024887 |   1.017559
23 | 12.974921 | 4000 | 13.099607 |  -0.124686
24 | 12.752677 | 4000 | 12.726487 |   0.026190
25 | 13.101506 | 4000 | 12.975908 |   0.125598
26 |  6.049184 | 1891 | 12.850560 |  -6.801376
27 |  5.109598 | 1595 | 13.078306 |  -7.968708
28 | 13.110981 | 4000 | 13.321215 |  -0.210234
29 | 13.140488 | 4000 | 12.805173 |   0.335315
30 | 12.865134 | 4000 | 12.908838 |  -0.043704
31 | 12.823497 | 4000 | 12.860801 |  -0.037304

Window 3

2026-10-26T20:53:56Z to 2026-10-26T20:56:29Z. All 96 exits are 0. The merged schedule has 0 overlaps, and each kind's own schedule has 0 overlaps.

code | success | Wilson 95% | median wall s | IQR s | ms/call | ceiling
anneal 3381f576 good_turing, default ceiling | 23/32, 10 prism finals | (0.546254905741, 0.844354195023) | 12.818385 | 5.056805 | 3.208254 | 4000, 12 retired
anneal 3381f576 one-third ceiling, post-hoc | 23/32, 9 prism finals | (0.546254905741, 0.844354195023) | 10.134553 | 8.459511 | 3.195376 | 4000, 20 retired
CREST v3.0.2 plus crest-tblite-link.patch, cap 4000 | 7/32, 2 prism frames on 2 runs | (0.110238362526, 0.387549936492) | 12.954974 | 0.160932 | 3.238743 | 4000 on every run

The default median's two central walls are seed 29 at 12.814733 s and seed 24 at 12.822036 s, both 4000 calls. Their average is 12.8183845 s, and the six-decimal print is 12.818385 s. The hinges are seed 17 at 6.728557 s (2117 calls) and seed 7 at 9.031621 s (2884 calls), then seed 10 at 12.931421 s and seed 25 at 12.942366 s, both 4000 calls. The lower hinge average is 7.880089 s. The upper hinge average is 12.9368935 s, and its six-decimal print is 12.936894 s. The IQR average is 5.0568045 s, and its six-decimal print is 5.056805 s. The ms/call median is 3.208254, the six-decimal print of the average of seed 8 at 3.20599675 and seed 28 at 3.21051075, both 4000 calls. That average is 3.20825375. The sum of walls is 379.621092 s. The minimum is 1.092850 s on seed 1. The maximum is 44.094317 s on seed 18. Refused 29, cold 15. CPU counts are 7, 5, 5, 4, 4, 3, 2, and 2 on CPUs 7, 1, 3, 2, 6, 4, 0, and 5.

The post-hoc median's two central walls are seed 11 at 9.455074 s (2906 calls) and seed 3 at 10.814033 s (3358 calls). Their average is 10.1345535 s, and the six-decimal print is 10.134553 s. The hinges are seed 23 at 3.989137 s (1285 calls) and seed 13 at 4.903489 s (1559 calls), then seed 2 at 12.870376 s and seed 21 at 12.941271 s, both 4000 calls. The lower hinge average is 4.446313 s. The upper hinge average is 12.9058235 s, and its six-decimal print is 12.905824 s. The IQR average is 8.4595105 s, and its six-decimal print is 8.459511 s. The ms/call median is 3.195376, the six-decimal print of the average of seed 31 at 3.19441625 (4000 calls) and seed 26 at 3.196334772 (1622 calls). That average is 3.195375511. The sum of walls is 316.740284 s. The minimum is 0.957458 s on seed 1. The maximum is 39.684830 s on seed 18. Refused 29, cold 13. CPU 7 ran no opt-in job. The counts on the other CPUs are 7, 7, 5, 4, 4, 3, and 2 on CPUs 2, 5, 4, 0, 3, 1, and 6.

CREST's median is the average of run 19 at 12.954740 s and run 15 at 12.955208 s, which is 12.954974 s. The lower hinge is the average of run 30 at 12.926452 s and run 8 at 12.931555 s, which is 12.9290035 s and prints as 12.929004 s. The upper hinge is the average of run 25 at 13.085453 s and run 13 at 13.094419 s, which is 13.089936 s. The IQR average is 0.1609325 s, and its six-decimal print is 0.160932 s. The quotient of the six-decimal median and 4000 is 3.2387435 ms/call, and the six-decimal print in the table is 3.238743. The sum of wall.txt is 415.841620 s. The minimum is run 21 at 12.693377 s. The maximum is run 0 at 13.353776 s. CPU counts are 6, 6, 5, 4, 3, 3, 3, and 2 on CPUs 4, 6, 7, 0, 2, 3, 5, and 1.

The difference of the six-decimal medians is 0.136589 s (12.954974 minus 12.818385). CREST's median is lower in this window than in the first two, which is why this difference of medians is the smallest of the three. The median of the 32 paired differences is -0.2531125 s, the average of seed 2 at -0.269684 s and seed 15 at -0.236541 s. 26 pairs are negative and 6 are positive.

Seven CREST runs have a frame inside the gate.

run 0, wall 13.353776 s, cage, RMSD 0.540617 Å, f0079.xyz
run 9, wall 13.158383 s, prism, RMSD 0.649017 Å, f0153.xyz
run 10, wall 13.107276 s, prism, RMSD 0.710874 Å, f0084.xyz
run 13, wall 13.094419 s, book, RMSD 0.640870 Å, f0154.xyz
run 18, wall 12.997452 s, cage, RMSD 0.727646 Å, f0007.xyz
run 24, wall 12.934320 s, cyclic-chair, RMSD 0.747500 Å, f0104.xyz
run 29, wall 12.945586 s, book, RMSD 0.698540 Å, f0009.xyz

IRA failures, all misses: run 1 has f0085.xyz through f0089.xyz, and no inside frame. Run 12 has f0045.xyz through f0048.xyz, and no inside frame. Run 21 has f0080.xyz and f0090.xyz through f0097.xyz, nine frames, and no inside frame. frames_scored is 180 on every run.

seed | default_s | calls | crest_s | default minus crest
 0 | 12.954179 | 4000 | 13.353776 |  -0.399597
 1 |  1.092850 |  362 | 12.804113 | -11.711263
 2 | 12.961907 | 4000 | 13.231591 |  -0.269684
 3 | 12.928225 | 4000 | 13.121807 |  -0.193582
 4 | 12.923094 | 4000 | 13.064535 |  -0.141441
 5 | 28.038492 | 4000 | 12.917547 |  15.120945
 6 |  3.134630 |  989 | 12.916374 |  -9.781744
 7 |  9.031621 | 2884 | 12.991044 |  -3.959423
 8 | 12.823987 | 4000 | 12.931555 |  -0.107568
 9 | 11.552796 | 2992 | 13.158383 |  -1.605587
10 | 12.931421 | 4000 | 13.107276 |  -0.175855
11 |  9.576271 | 2959 | 12.937192 |  -3.360921
12 |  2.346072 |  748 | 12.824902 | -10.478830
13 | 12.642728 | 4000 | 13.094419 |  -0.451691
14 | 12.987528 | 4000 | 12.868138 |   0.119390
15 | 12.718667 | 4000 | 12.955208 |  -0.236541
16 |  2.867732 |  922 | 13.030905 | -10.163173
17 |  6.728557 | 2117 | 12.936700 |  -6.208143
18 | 44.094317 | 4000 | 12.997452 |  31.096865
19 | 11.833607 | 3713 | 12.954740 |  -1.121133
20 |  5.340118 | 1690 | 13.011789 |  -7.671671
21 | 12.852007 | 4000 | 12.693377 |   0.158630
22 | 14.170295 | 4000 | 13.132593 |   1.037702
23 | 13.125635 | 4000 | 12.972030 |   0.153605
24 | 12.822036 | 4000 | 12.934320 |  -0.112284
25 | 12.942366 | 4000 | 13.085453 |  -0.143087
26 |  5.990651 | 1891 | 12.950374 |  -6.959723
27 |  4.982389 | 1595 | 12.935840 |  -7.953451
28 | 12.842043 | 4000 | 12.923824 |  -0.081781
29 | 12.814733 | 4000 | 12.945586 |  -0.130853
30 | 12.857201 | 4000 | 12.926452 |  -0.069251
31 | 12.712937 | 4000 | 13.132325 |  -0.419388

What matched, and what moved

The default and opt-in search columns match across the three windows, seed by seed: energy, isomer, RMSD, reason, hit, force_calls, hops, quenches, first_hit_calls, first_hit_isomer, first_prism_calls, saturated, refused, cold, single points, and every good_turing_trace line. wall_seconds, first_hit_wall_seconds, and first_prism_wall_seconds move, and so does the CPU a job landed on. Twenty-seven seeds have a first hit, and all twenty-seven first-hit walls differ from window 1 in both later windows. The five seeds with no first hit stay "none". tblite_singlepoints is force_calls + 5 + tblite_cold_retries on every seed of every arm. Every start and every best geometry is intact. Stderr has no DEALLOCATE and no "ERROR in libira_match". Abort count is 0. The lowest search energy is seed 26, prism, -829.8451244679685 eV. The highest is seed 2, unassigned, -829.7897938858008 eV. None of the bests reach the prism reference -829.852227565236 eV. The reruns did not show a bug, so the commits were left as they are.

On the default arm, twelve seeds retire and twenty charge 4000, on the same seeds as v6. The retired call counts are 362, 989, 2884, 2992, 2959, 748, 922, 2117, 3713, 1690, 1891, and 1595, on seeds 1, 6, 7, 9, 11, 12, 16, 17, 19, 20, 26, and 27. The opt-in arm retires twenty and leaves twelve at 4000, the same twelve as v6: the five with no witness, the four whose best geometry stays outside the gate, and seeds 5, 10, and 29. The cold-retry totals are 15 and 13 because seeds 17 and 23 stop on the opt-in arm before the extra retry. The anneal Wilson lower bound 0.546 sits above each window's CREST Wilson upper bound: 0.318, 0.353, and 0.388.

Each CREST run writes 180 frames, nframes.txt is 180, the cap line says 4000, and the optimizer prints "0 of 180 structures successfully optimized". An empty optimized ensemble is not a hit. The geometric score is the 180 MD frames. The classifier is the scored water_hexamer binary. It prints "full_runs: crate 0.11.1", and WATER_FORCE_BUDGET=1 on that classification only. iMTD was not given -samerand and was not given --input toml. The 32 trajectory hashes inside each window are distinct, and no hash is shared across the three windows, so the 96 trajectories are distinct. crest-cap4000.csv counts every gofee_geometry line, including the lines whose isomer_reason is "species-aware IRA match failed". Those lines have no isomer_rmsd_A. The window 1 CSVs are byte for byte the v6 CSVs.

Machine

Intel Xeon, family 6, model 207, 8 cores, 1 thread per core, 1 socket, 2400 MHz, KVM, CPUs 0-7. Each process had OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1, NUMEXPR_NUM_THREADS=1, RAYON_NUM_THREADS=1, and taskset -c on one CPU. CREST had -T 1. The launch order is seed 0 to 31, and within each seed the default anneal, then the CREST run, then the opt-in anneal. A free-CPU check refused a launch while that CPU still had a live pid. Placement is the first free CPU in 0-7. It is not seed modulo 8. During window 1, /proc status Threads on water_hexamer was 2 in 594 samples and 1 in 73 samples, and Threads on the crest process was 1 in 380 samples. During window 2 the counts were 2 in 592, 1 in 69, and crest 1 in 382, plus one sample of a date process at Threads 1. During window 3 they were 2 in 592, 1 in 69, and crest 1 in 384, plus one date sample at Threads 1. The date sample is the wall-clock command in the CREST slot. The second water_hexamer thread is the rayon pool at RAYON_NUM_THREADS=1. readlink -f of libopenblas.so.0 is /usr/lib/x86_64-linux-gnu/openblas-pthread/libopenblasp-r0.3.26.so. gcc and gfortran are 13.3.0. meson is 1.12.1. rustc and cargo are 1.99.1. CREST wall.txt is date +%s.%N around the crest process only. The classifier runs on the same CPU after that interval, and its time is not in wall.txt. The overlap rule counts a conflict when the next start on the same CPU is strictly earlier than the previous end. Equal timestamps are disjoint.

One engine

tblite 0.7.0, commit fa8a4416e8fe093d0075bc10ac875494c2a449a9, tag v0.7.0. Library /tmp/h2h/tblite-prefix/lib/libtblite.so.0.7.0, sha256 75ae1d12707103da5f4af620156435fbd7c0b0adb105bab29d156e13ab9b6845. Both codes link it. That file was not replaced.

CREST 3.0.2 was not forked. The scored stub is the existing /tmp/h2h/crest-build/crest, sha256 40713e2d961d13fd58a23bb5995f3677b4c274f51ce6860ab38ddf730198121f. libcrest.so sha256 0781808e15a83a8a3495ad870652e4ac91f9879ae4b99edde2dc0ce001994366. The live tree was not reconfigured and ninja was not run. crest-tblite-link.patch in this directory is the v4 file, byte for byte, sha256 e7db353dc479b43f36b6ee7cbeee0f3049c49c72e28b7cbb3f30198cee7dbc07.

Anneal binary /tmp/anneal-target/release/examples/water_hexamer, 7344648 bytes, sha256 963822955120cdf10df179450d4f79cbcb7d33319a02625a9663c1d1412fdb88, mtime 2026-10-26 20:32:24Z. The same sha is recorded in each window's campaign file. Built with IRA_LIB_DIR=/tmp/h2h/ira/lib, CARGO_TARGET_DIR=/tmp/anneal-target, --release --offline --example water_hexamer --features rgpot-ex,featomic,bank-rpc,ira. Tip 3381f5763f54a2eba142ac5d7eeed261bae57b28. Tree 6a04394260ce3a593b1927efda8b0f708c6d1375. The branch has no upstream and was not pushed. Author and committer of the two commits are Rohit Goswami <rgoswami@ieee.org>. Each commit is unsigned. None of the messages has a trailer. The crate version is 0.11.1.

The scored loader is /tmp/h2h/tblite-prefix/lib/libxtb_engine.so, sha256 750f755b32fc73f37c0eaff5fa6b1f7aea69b330893f5b93ebf7910a2b70fd63, built from rgpot_tblite.c in this directory, sha256 f354ce8aa2f1e6babda5f7c28eafa600b7ece4aecd4b75d6d444e02a1a7aaa82. ASE_PYTHON was unset. PAPER_SMOKE was unset. Each seed log prints calculator rgpot, method 3, accuracy 0.01, etemp 300 K, maxiter 500, charge 0, uhf 0, and the loader prints tblite 0.7.0 source fa8a4416.

libira.so is /tmp/h2h/ira/lib/libira.so, sha256 2924205efff3133bb28e44e682740597916a371b0c1982da44aef024352bc929. It was not rebuilt. Commit 82f278c6cdf8abfafc7d2db85266207661ddaaa1 is unchanged.

Isomer gate

The geometries are the ESI Cartesian coordinates of A. Malloum, J. J. Fifen, Z. Dhaouadi, S. G. Nana Engo and J. Conradie, New J. Chem., 2019, 43, 13020-13037, DOI 10.1039/C9NJ01659G, structures labelled Prism, Cage, Book, and Cyclic. Those coordinates are M06-2X. The energies here are the GFN2 reoptimization from the first handoff, on this same tblite. The paper's DFT energies are not used. The binary prints isomer_gate_A 0.784715, reason "half the minimum inter-reference IRA RMSD". Intact means every oxygen has exactly two hydrogens within 1.2 Å.

isomer | CREST TOTAL ENERGY Eh | rgpot reference_energy eV | rgpot max_force eV/A
prism | -30.4965068660 | -829.852227565236 | 0.000984
cage | -30.4963532466 | -829.848047690514 | 0.000888
book | -30.4939273972 | -829.782037108920 | 0.000584
cyclic-chair | -30.4903855812 | -829.685659003916 | 0.000148

The per-call cache and the reason the default ceiling leaves a clean tripleton running are the v6 measurements, on this same binary. They were not repeated. The seed 0 paired saving on the cache was 0.264964 s with the trajectory unchanged. The pre-cache profile put 76.20% of that seed in libtblite and OpenBLAS.

LJ

LJ recommended() does not install the witness checkpoint and does not call the water SOAP path. The LJ rows were not rerun. They are the v4 files, byte for byte.

LJ38: 63/72, Wilson 95% CI (0.779189462758, 0.932822157794), every seed charged 400000, config digest c1641fc1630d4d99d0d2d348a79c36ac67dcaaf495836a83c9c5a36dd2727782. Reference -173.928427.

LJ75: 27/48, Wilson 95% CI (0.422750174198, 0.692987309593), every seed charged 4000000, config digest 0e0217eefd28d081a16e8769ae79d3ad577e05a28dae2c5ee0bee8b66d9b2fce. Reference -397.492331.

Pieces

Two commits on 33d553a5, already in the v6 row, and not changed after these windows. Author and committer Rohit Goswami <rgoswami@ieee.org>, unsigned, no trailers.

commit | insertions | deletions | what landed
1332397be31a6c3590f1ad80030b1d0c7a5de1b7 | 222 | 13 | SOAP neighbourhood cache
3381f5763f54a2eba142ac5d7eeed261bae57b28 | 144 | 9 | opt-in one-third witnessed ceiling, default ceiling unchanged

Cargo.toml, Cargo.lock, .github/workflows/ci.yml, and CHANGELOG are untouched by these two commits. The gates recorded in ../h2h-water-v6/RESULTS.md were not rerun. The tree was not rebuilt between the windows. The scored binary sha is the sha above on every window.
