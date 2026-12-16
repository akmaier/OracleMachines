# AF6: With two fixes, AE5's Hall route certifies all six capacity UNSAT sources of AD5's undecided list, including the three sched* sources AE5 missed. The fixes are the positive pigeon family when W84 picks fewer clauses, and v4's 'subsets' justification for subset-encoded holes. The wphp_subset sources drop from 13 s / 1,100 s to 1.1 s / 5.3 s including verification, so "< 1 s" holds for neither; the sched* diagnosis is confirmed. With these, the new routes cover 12 of AD5's 30 undecided W6 sources

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF6.

## Fixes (`experiments/claude_af6_hall_fixes.py`, base `41a09ecbe`)

**(a) Pigeon family.** AE5 used X60.holes_of (W84's longest variable-disjoint family) unless it failed outright. On the sched* sources W84 picks too few clauses, because the width-3 encoding clauses compete with the width-3 job clauses:

| source | W84 family | true job clauses |
|---|---|---|
| sched_4_400 | 81 | 400 |
| sched_4_200 | 39 | 200 |
| sched_subset_4_400 | 83 | 400 |

The holes are then wrong, and the capacitated matching finds no Hall violation. Fix: when the all-positive clauses are variable-disjoint and outnumber W84's family, they are the pigeons, and the holes are the components of the remaining clauses (AE3's rule).

**(b) Subset holes.** A hole whose local clauses are exactly all negated (c + 1)-subsets of its literals gets `subsets: true`. v4 checks every such clause against the source with no proof, instead of AE5's CDCL capacity proof.

The rest is AE5's route: per-hole CDCL capacity otherwise, then the capacitated matching, then the Hall set S / Q, then an oracle-cert-4 capacity_hall on the bytes, checked by v4.

**Results file:** `run.json` `a986b198…`. Load ≈ 22.

## Result

| W6 id | source | pigeon rule | pigeons / holes | Hall set S / Q / capacity | subset holes | build | v4 verify | total |
|---|---|---|---|---|---|---|---|---|
| 02532 | wphp_subset_4_4 | positive_family | 17 / 4 | 17 / 4 / 16 | 4 | 0.91 s | 0.23 s | 1.14 s (AE5: 13.0 + 8.3 s) |
| 02534 | wphp_subset_5_4 | positive_family | 21 / 4 | 21 / 4 / 20 | 4 | 2.94 s | 2.31 s | 5.25 s (AE5: 1,100.6 + 725.6 s) |
| 02526 | sched_4_400 | positive_family | 400 / 802 | 41 / 10 / 40 | 10 | 0.52 s | 0.43 s | **certified** (AE5: no Hall set found) |
| 02524 | sched_4_200 | positive_family | 200 / 398 | 21 / 5 / 20 | 5 | 0.59 s | 0.40 s | **certified** (AE5: none) |
| 02542 | sched_subset_4_400 | positive_family | 400 / 799 | 41 / 10 / 40 | 10 | 0.54 s | 0.43 s | **certified** (AE5: none) |
| 02910 | sched_adder_4_400 (control) | positive_family | 400 / 794 | 41 / 10 / 40 | 0 (CDCL capacities) | 1.03 s | 0.33 s | certified (as in AE5) |

* **6 / 6 certified.** The sched* Hall sets are the generator's planted restriction: a job set of kq + 1 confined to q machines (q = 10 at a = 400, q = 5 at a = 200).
* **The claim's diagnosis holds:** X60 / W84 grouped jobs and machines wrongly on the sched* sources.
* **"< 1 s" for the subset sources fails.** The time goes into enumerating C(m, c + 1) subsets: 2,380 per hole at m = 17, c = 4; 54,264 at m = 21, c = 5. It is spent both when matching the hole's clauses and in v4's check. It is still 10–300× faster than AE5's CDCL capacity proofs.

## Reading

* **The capacity routes now cover every Hall-structured UNSAT source on AD5's list.** AE5 + AF6 together reach 12 / 30: 6 SAT by matching and 6 UNSAT by Hall sets. That would satisfy AE5's original ≥ 10 claim.
* **The remaining 18** are random, planted or other SAT without pigeon structure (10), and UNSAT without capacity structure (8): random 3- / 5-CNF near the threshold, complete_q5, a240, v47_d12.
* **Pigeon-family detection should not rely on clause length alone** when the encoding clauses are as long as the pigeon clauses. Positivity plus disjointness is the sturdier signal here, but not under sign-flipping renamings, where W84's orientation logic is still needed.

## Files

* Code: `experiments/claude_af6_hall_fixes.py`
* Results: `experiments/results/af6-hall-fixes/run.json`
