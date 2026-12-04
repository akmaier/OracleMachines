# Recovering point classes in signed pair-incidence grids

**One counting rule handles every certified pair-incidence grid with a bounded number of interchangeable point classes.** The dispatcher recovers the classes from shuffled cubic factor masks and allows arbitrary point phases. On the three previously excluded dense cases it found classes of sizes 4+4, 6+6 and 8+8. The verified counts cost **237, 407 and 621** coefficient steps under the same 4,096-step cap. Replaying all 60 inputs raised coverage from 51 to 54 and lowered the price on nine. Both signs can induce graphs of unbounded treewidth throughout this family. [Measurements](../experiments/results/cnf-cubic-point-classes/build.json) · [Earlier exception-graph counter](cubic-pair-signs.md)

## Which points can share a weight?

The input is an XOR of affine cubic products in physical coordinates. For $k\ge4$ points the existing grid and pair-incidence checks recover the point shore, one vertex for each unordered pair of points, and the phase of each axis. Put an edge between two points when their pair has negative phase. In this graph, a transposition of $u,v$ preserves all pair signs precisely when their neighborhoods agree at every third point. The number of equivalence classes is the graph's **neighborhood diversity**, as defined by Lampis. Points with opposite individual phases can share a graph class because their phases enter its signed counting polynomial. [Lampis, Definition 1](https://www.lamsade.dauphine.fr/~mlampis/papers/metatheorems_journal.pdf#page=5) · [Grid and phase recovery](cubic-pair-signs.md)

For nonadjacent twins the open neighborhoods agree. For adjacent twins the closed neighborhoods agree. Transpositions preserving the edge set form classes because conjugating the swap of $v,w$ by the swap of $u,v$ gives the swap of $u,w$. Consequently each class is a clique or an independent set, and between two classes all signs agree. Any partition allowing arbitrary independent permutations within each part must refine these classes. The implementation hashes the open and closed neighbor masks and takes the union of the two groups for each representative. Building the adjacency takes one sign lookup per pair. This avoids permutation search. The benchmark independently tries transpositions against the withheld original labels and checks every recovered membership. [Implementation](../experiments/cnf_cubic_point_classes.py) · [Measurement driver](../experiments/measure_cnf_cubic_point_classes.py)

## Exact sum and resources

For a class of size $n_a$ with $p_a$ negative point phases, the signed multiplicity for choosing $z_a$ zero point bits is the coefficient of $x^{z_a}$ in $(x-1)^{p_a}(x+1)^{n_a-p_a}$. The signed binomial recurrence obtains all coefficients in $n_a+1$ entries. Zero coefficients eliminate entire weights. For example, four positive and four negative phases give $(x^2-1)^4$, with five surviving weights out of nine.

Write $i=\sum_a z_a$. Choose as exceptions the sign occupying fewer class interiors and class pairs, and let $d_a$ be the exceptional degree of a point in class $a$. The number $E_2$ of exceptional pairs with both endpoints zero is the sum of $\binom{z_a}{2}$ over exceptional interiors and $z_a z_b$ over exceptional class pairs. Counting incidences then gives $E_1=\sum_a z_a d_a-2E_2$ and $E_0=|E|-E_1-E_2$. The total numbers of pairs with zero, one and two zero endpoints are $C_0=\binom{k-i}{2}$, $C_1=i(k-i)$ and $C_2=\binom{i}{2}$. With background sign $s$, the contribution from this profile is its signed multiplicity times

$$
\prod_{d:C_d>0}\big((-3)^{i-d}+s\big)^{C_d-E_d}\big((-3)^{i-d}-s\big)^{E_d}.
$$

Every assignment in a profile has the same pair product. Summing the profiles, adding the common-axis channel and applying the earlier physical normalization gives the exact answer, including zero factors. [Derivation of the pair product and normalization](cubic-pair-signs.md)

With $t$ classes and $b$ exceptional class cells, let $P$ be the product of the numbers of nonzero coefficients in their respective rows. The implementation prices $(k+t)+3(k+1)+2+P(3t+b+15)$ coefficient steps. The first terms pay for the signed coefficients, power tables and final channels. Each profile pays for the three per-class accumulations, the exceptional cells, five endpoint counts, three differences, six powered factors and the final sum. Coefficients are built during pricing, including on queries that exceed the cap. The work to price a plan is polynomial even when its estimate is exponential. The dispatcher compares it with the older exceptional-edge and flat-interface routes. The December 4 background review also distinguishes acquiring a description from exploiting a supplied one. Measurements record recognition, checking and end-to-end dispatch separately from counted arithmetic. [Daily background review](pequalnp-watch.md#4-december-2026-noon--hidden-cubic-blocks-and-the-cost-of-fixing-input-bits)

One evaluator handles every coloring of the at most $t(t+1)/2$ class cells. Its specialization consists of the quotient cells, sizes, degrees and coefficient rows. Profiles stream through one loop. The evaluator stores at most $k+t$ signed coefficients, two power tables of length $k+3$, one current profile and the quotient cells. Acquisition also uses $k$ adjacency masks of $k$ bits each. For fixed $t$, $P\le\prod_a(n_a+1)\le(k+1)^t$. Integer bit lengths are polynomial since there are $O(k^2)$ pairs and each contributes a factor of $O(k)$ bits. This gives polynomial recognition and exact counting on the stated factor-mask family for each fixed class bound.

**Stability under sign changes.** Flipping $f$ arbitrary pair signs touches at most $2f$ points. Within every old class the untouched points still have identical signed neighborhoods outside each candidate twin pair. Isolating the touched points gives a valid partition with at most $t+2f$ classes and at most $4^f(k+1)^t$ unpruned weight profiles. The recovered maximal classes may merge some parts, which can only lower this upper bound. The recognizer derives its partition directly from the edited signs.

## What fit the budget

A negative clique on the first half of the points forms the dense control. All other pairs are positive unless the row specifies a flip. Mixed phases use the alternating point mask. Uniform point phases here are positive. On a 33-case panel chosen to exercise the boundary, 24 cases fit and the previous dispatcher admitted seven. This panel includes the three replayed dense controls.

| Points | Pair pattern | Point phases | Class sizes | Surviving profiles | Class steps |
|---:|---|---|---|---:|---:|
| 12 | Dense control | Mixed | 6, 6 | 16 | 407 |
| 16 | Dense control | Mixed | 8, 8 | 25 | 621 |
| 20 | Dense control | Uniform | 10, 10 | 121 | 2,749 |
| 16 | Three groups with block-constant signs | Mixed | 5, 5, 6 | 144 | 3,816 |
| 16 | One flip inside the clique | Mixed | 2, 6, 8 | 40 | 1,112 |
| 8 | One flip across the two classes | Uniform | 1, 1, 3, 3 | 64 | 1,961 |
| 12 | One flip across the two classes | Uniform | 1, 1, 5, 5 | 144 | 4,377 |

The Gray comparator receives the signed chart and the same arithmetic cap. On the 12-point mixed dense input, Gray enumeration visits 4,096 point assignments and costs 16,849 steps after batching identical products. On eight points with two disjoint cross flips, Gray enumeration costs only 1,687 steps and fits. The class route costs 5,659 and the previous dispatcher needs 29,184. The Gray method is a measured comparator. For a 12-point path, the existing exception messages retain their advantage and the dispatcher selects them at 2,440 steps.

For a three-part chart of sizes 3, 4 and 4 we tested every assignment of signs to the six class cells with the partition withheld. Of the 64 charts, 44 required three classes, 18 merged to two and two merged to one. All 64 counts matched a separate physical parity calculation on the supplied groups. Eight physical re-encodings tested point permutations, changes of basis, factor order and exchanging the two shores. Within each of two sign patterns the count was invariant, and all eight took 839 steps. Two disjoint triangles and a six-cycle both have six points of degree two, yet the exact counts differ. The counter recovers two classes for the triangles and six for the cycle. Regression tests check every point transposition on all 1,024 five-point sign graphs and verify counts for all 2,048 four-point choices of point, pair and common phases. They also check a physical pin, a free coordinate and an output flip at the exact cap. [Regression tests](../solver/test_cnf_cubic_block_counts.py)

Point signs can move the budget boundary even with the same two pair classes. The 24-point uniform-phase control was recovered from 6,072 shuffled cubic blocks and admitted at 3,821 steps. The 25-point control had 6,900 blocks and was priced at 4,111, exceeding the cap by 15. Evaluating its recovered chart independently of the cap agreed with the 20,373-bit physical reference count. With alternating phases on a supplied chart, 46 points cost 12,863 steps, 48 cost 3,917 and 52 cost 4,527. At 48 points each class is exactly balanced in phase, so the two weight tables have only 13 nonzero coefficients each. Larger size alone does not determine admission. [Outputs, exact count digests and resource measurements](../experiments/results/cnf-cubic-point-classes/build.json)

The recorded 24-point counter took 35.8 seconds from physical masks to the exact count. Its prepared-chart sum took 3.07 milliseconds, and the previous dispatcher took 68.1 seconds to price and decline the same input. On the 12-point mixed control the end-to-end counter used 4.29 MB of peak traced Python allocations, compared with 1,488 bytes for evaluating the prepared chart. These are individual runs. The 4,096-step arithmetic cap excludes raw-mask acquisition. The artifact includes the raw-panel exact counts in hexadecimal and digests for the larger chart-only checks.

## A boundary for independent point swaps

Take two shores of $h\ge4$ points. Color every pair inside the first shore negative and add a negative perfect matching between the shores. Every point now has its own twin class. Points on different shores have different degrees, and the matched neighbors distinguish points on the same shore. The negative and positive graphs each contain an $h$-clique. With all point phases positive, the class loop visits exactly $2^{2h}$ profiles, and both uniform-background exception graphs require width at least $h-1$. These bounds apply to those two specific representations.

The matching still admits any simultaneous permutation of its pairs. Group a point subset by how many pairs select neither endpoint, only the first, only the second, or both. With the pairing supplied there are $\binom{h+3}{3}$ profiles. If $a$ first endpoints and $b$ second endpoints are selected and $c$ pairs select both, exactly $\binom a2+c$ negative pairs have both endpoints selected. Exactly $a(h-a)+a+b-2c$ have one endpoint selected. The multinomial multiplicity and these endpoint counts suffice for an independent physical parity sum. The verifier reproduced the exact answer at 8, 12 and 16 points. At 16 points the verifier evaluated 165 profiles. The dispatcher priced the individual-point loop at 65,536 profiles and declined before traversing them. Each verifier profile requires several arithmetic operations.

**Next conjecture.** Recover the two shores and their pairing from signed neighborhoods, and price the four joint pair states under the same cap. Include incomplete matchings, unequal shores and mixed phases. Cross-check exact physical counts and test when this representation loses to ordinary point classes or exception messages.

~~~sh
python3 -m experiments.measure_cnf_cubic_point_classes /tmp/cubic-point-classes.json
python3 -m unittest solver.test_cnf_cubic_block_counts
~~~
