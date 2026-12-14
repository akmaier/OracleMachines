# AA11: v7j's recognition predicates overlap heavily on W6 (2,258 of 3,500 pass two or more); a partition exists only through the route-order tie rule; the residual cell holds 154 sources, 8 of them uncertified

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA11.

**December 14 review.** The full v7j complement in this run has 45 sources. Eight have zero predicate matches, 25 have one and 12 have multiple. Four of the ten predicate pairs had zero observed intersections on this corpus. The XOR and split predicates explicitly require the pigeon predicate in the implementation. [Independent recount](2026-12-14-daily-review.md)

## Recognizers and method (`experiments/claude_aa11_partition.py`)

Recognizers are taken from the frozen v7j policy (X125 v7i) in its own route order. Each comes with the cheap predicate that decides whether its route is *attempted*, i.e. recognition, not the certificate the route then builds.

| | predicate | route it opens |
|---|---|---|
| R1 `sat_shape` | `Y2.sat_shape_v4` | pair-first SAT (X53 / X57) |
| R2 `pigeon` | `W84.pigeon_family` nonempty and `X56.p0` | weak-PHP routes: tree / tree_binary / construct / shape |
| R3 `xor` | `Y2.xor_triples`, on R2's inputs | tree_binary (X90) instead of tree (W116) |
| R4 `split` | `Y2.artificial_split` on R2's holes | canonical order (+canon) |
| R5 `random` | `X125.random_cnf` | the gated probSAT slice |
| R0 fallback | X1's plan: w8 → v67 → CDCL | accepts every input |

* **Measured on all 3,500 W6 sources:**
  * each predicate's value and CPU;
  * every pairwise overlap, with an example;
  * a cross-tabulation against the route that certified the source in AA1 (v7j).
* **Command:** `python3 -m experiments.claude_aa11_partition W6DIR`
* **Base:** `26be3962`.
* **Results files:**
  * `run.jsonl` sha256 `6e1daab2…b421`;
  * `run.json` sha256 `264e05cf…1c35`.

## Result

| predicate | accepts (of 3,500) | recognition CPU, total / max |
|---|---|---|
| sat_shape | 324 | 3.9 s / 25 ms |
| pigeon (+ p0) | **3,229** | 12.4 s / 0.24 s |
| xor | 1,253 | 18.8 s / 0.70 s |
| split | 36 | 143.3 s / 1.20 s |
| random | 859 | 3.1 s / 50 ms |

**Overlaps (pairs), with one example each:**

| pair | sources | example |
|---|---|---|
| sat_shape & pigeon | 207 | `archive_1008` |
| sat_shape & xor | 94 | `c3_forced_chain_unsat_None` |
| pigeon & xor | 1,253 (xor implies pigeon) | `guarded_star_k7_sat_None` |
| pigeon & split | 36 (split implies pigeon) | `c3_exhaustive_1150` |
| pigeon & random | 859 | `archive_890` |
| xor & split | 3 | `c3_exhaustive_1150` |
| sat_shape & split, sat_shape & random, xor & random, split & random | 0 | — |

* **The predicates are not a partition.**
  * Only 1,088 sources pass exactly one; 2,258 pass two or more.
  * xor ⊂ pigeon and split ⊂ pigeon hold by construction.
  * Every random-gate source is also pigeon-accepted.
  * sat_shape overlaps pigeon on 207.
* **The pigeon predicate is a broad entry gate, not a family recognizer.**
  * W84 finds a pigeon-like positive clause family in 3,229 of 3,500 sources, and p0 rarely rejects.
  * Of those 3,229, 2,425 are certified by v67, 352 by w8 and 234 by CDCL, i.e. by the fallback. 58 are certified by pair-first and 3 by probSAT. Only 122 are certified by a pigeon route: tree 20, tree_binary 11, construct 58, shape 31, shape+canon 2. 35 are uncertified.
* **The families X16 names** (adder, totalizer, modulo totalizer, mixed) are separated only *after* recognition, by whether W116 / X90 / X73 succeed. They are not separated by any cheap predicate.

## Tie rule, its cost, and the induced partition

* **Tie rule: v7j's route order.** Each input belongs to the first route that accepts **and certifies** it; a route that accepts but declines passes the input on. This makes the cells disjoint by construction: every source has exactly one certifying route, or is uncertified.
* **Cost of the rule.** The rule's recognition cost is the predicates evaluated before the winning route: at most sat_shape + pigeon + xor + split ≈ 2.2 s in the worst case here (max per predicate), and typically under 0.1 s. Plus the CPU of every route that accepted and declined, which AA1 / X123 log per attempt.
* **Cells in AA1 (v7j):**
  * pair-first 152 (`pair_first_pair` 122 + `pair_first_any` 30);
  * weak-PHP routes 122;
  * v67 2,534;
  * w8 397;
  * CDCL 247;
  * probSAT 3;
  * uncertified 45.

## The residual cell (no recognizer R1–R5; only the fallback R0)

* **154 sources** are accepted by no predicate. The fallback certifies 146 of them (v67 95, w8 39, CDCL 12), and **8 remain uncertified**:
  * `exact4_sat_164`, `exact4_sat_renamed_84`, `exact4_sat_renamed_164`;
  * `random_sat_120`, `random_sat_198`, `random_sat_renamed_120`, `random_sat_renamed_198`;
  * `wphp_subset_5_4`.
* **The residual cell is nonempty on the domain "W6 under v7j with a 10 s clock",** exhibited by these 8 sources.
  * The random_sat instances miss X125's random gate because their clause widths are not uniform.
  * exact4_sat is an exact-cover encoding with no recognizer here.
  * wphp_subset is pigeon-shaped, but p0 rejects its C(m, k + 1) subset clauses.

## Consequence

* **The recognizer family is a cover with heavy overlaps, not a partition.** Disjointness holds only for the four predicate pairs measured at 0. The partition the policy actually uses comes from the route order plus "certified or declined", and its cells are named above.
* **The residual cell is not empty.** On W6 it holds 8 uncertified sources of three named families, none recognized by any route's predicate.

## Files

* Code: `experiments/claude_aa11_partition.py`
* Results: `experiments/results/aa11-partition/run.jsonl`, `run.json`
