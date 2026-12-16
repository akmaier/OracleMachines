# AE3: All six of AD5's undecided W6 wphp SAT sources are recovered by a direct matching model in 1.8–2.9 s of route CPU at load ≈ 19. The union timed out on all six at 10 s. Each model satisfies every clause of its original bytes. One source (the subset encoding) needs a fallback pigeon rule, because W84's longest-clause family picks the encoding's own clauses

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE3.

## Route (`experiments/claude_ae3_matching_models.py`, base `42cff187f`)

| stage | what it does |
|---|---|
| parse | verify_model.read_dimacs, once |
| structure | X60.holes_of: W84's pigeon family and the holes (pigeon literals + the hole's local encoding clauses) |
| structure fallback | used when X60 yields < 2 holes or an indivisible count: pigeons = the all-positive, variable-disjoint clauses; holes = connected components of the remaining clauses |
| matching | capacity k = #pigeons / #holes (a SAT wphp has exactly kn pigeons); each pigeon takes the least-loaded hole of its literals that has room, and its other pigeon literals are false |
| holes | per hole, its local clauses with its pigeon literals fixed as units, solved by V89 CDCL (one hole's encoding: small); the hole's model fixes its auxiliaries |
| check (separate) | the assembled model on every clause of the original bytes |

The route uses no truth labels. The numbers are CPU at host load ≈ 19.

**Results file:** `run.json` `d9ac8ae5…`.

## Result

| W6 id | generator | MB | structure rule | k / pigeons / holes | parse | structure | matching | holes | **route** | model | check |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 02535 | wphp_subset_sat_5_4 | 3.9 | **positive_family** | 5 / 20 / 4 | 0.34 | 1.33 | 0.00 | 0.43 | **2.11 s** | ✓ all clauses | 0.06 s |
| 02583 | wphp_sinz_sat_5_64 | 4.1 | X60 | 5 / 320 / 64 | 0.32 | 0.57 | 0.01 | 0.90 | **1.80 s** | ✓ | 0.11 s |
| 02807 | wphp_bubble_sat_4_64 | 4.5 | X60 | 4 / 256 / 64 | 0.36 | 0.66 | 0.01 | 1.19 | **2.21 s** | ✓ | 0.17 s |
| 02871 | wphp_order_sat_4_64 | 6.0 | X60 | 4 / 256 / 64 | 0.46 | 0.79 | 0.01 | 1.39 | **2.64 s** | ✓ | 0.21 s |
| 02895 | wphp_adder_sat_3_64 | 6.4 | X60 | 3 / 192 / 64 | 0.47 | 0.85 | 0.01 | 1.27 | **2.59 s** | ✓ | 0.16 s |
| 02903 | wphp_adder_sat_4_64 | 7.9 | X60 | 4 / 256 / 64 | 0.55 | 1.03 | 0.01 | 1.33 | **2.91 s** | ✓ | 0.19 s |

**6 / 6 recovered, all within 10 s.**

**The first run, without the fallback, recovered 5 / 6.** On 02535, W84's family (the longest variable-disjoint clauses) picked 12 of the 155,040 negative width-6 subset clauses instead of the 20 positive width-4 pigeon clauses. That gave one "hole" and an unsatisfiable local problem. The positive-family fallback fixes it, and is used only when X60's split fails.

## Reading

* **The SAT side of large wphp needs no search over the whole formula.** A capacity-respecting matching is immediate, and each hole's encoding is completed by a tiny local CDCL. The union's search routes (probSAT, CDCL) time out on these 4–8 MB inputs, while the matching route stays near 2–3 s, mostly parse and hole recovery.
* **Soundness rests on the full model check, not on the structure guess.** A wrong family or a wrong k could only make the route decline (hole UNSAT, or no hole with room). It could never certify a wrong answer.
* **For AE5:** these 6 are the first new decisions on AD5's undecided list. 24 remain.

## Files

* Code: `experiments/claude_ae3_matching_models.py`
* Results: `experiments/results/ae3-matching-models/run.json`
