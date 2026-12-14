# AB8: the one-clock complement (X149's 42 W6 misses: 20 SAT, 22 UNSAT) by family: independent 120 s fallbacks decide 12 (9 SAT models, 3 refutations; 0 wrong), one source (02582) was certified in another run, and 29 resist both; two concrete challenges are shaped-Hall SAT at a = 400 with noise rate ≥ 1 and the ordering principle at n = 40 / 60

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB8.

## Setup (`experiments/claude_ab8_complement.py`, base `336bb96e`)

**Inputs:** every W6 source X149's v7k did not certify: 42 = 20 SAT + 22 UNSAT by generator truth. It contains the 21 UNSAT misses inherited from AA1's v7j and the Sinz source 02582. Each source's bytes are checked against AA1's `bytes_sha256` (`sources.json`'s `sha256` is a different identity hash). Both hashes are in `run.jsonl`.

**Per source:**

* **family:** the generator name without size / seed suffix;
* **AA11 cell:** the five gate predicates (sat_shape, pigeon, xor, split, random), via `AA11.predicates`, and how many fire;
* **other runs:** certification within 10 s in any other recorded full-W6 run (AA1 v7j / v7, X175 v7k11 / v7j, X172 v7k11t);
* **two independent fallbacks** outside the clock, each in its own process with a 120 s CPU limit and checked independently:
  * V89 CDCL: a refutation is checked by v6's RUP checker, a model on every clause;
  * X160's adaptive probSAT: the model is checked on every clause.

**Results files:** `run.jsonl` (`366b12ac…`), `run.json` (`802ccbf7…`).

## The complement (42 sources)

**AA11 cells:** zero 8, one 23, multiple 11.

**Fallbacks:**

* **CDCL:** 3 refuted, 5 models, 34 timeouts.
* **probSAT:** 8 models, 34 without one.
* **Decided by either:** 12. Wrong: 0.

| family | n | SAT / UNSAT | AA11 cells (fired predicates) | decided by a fallback (how, CPU) | other runs |
|---|---|---|---|---|---|
| shaped-Hall SAT (`sat_*`) | 8 | 8 / 0 | one (pigeon) | **4**: probSAT at a = 200 rate 2 (0.6 / 0.8 s), a = 400 rate 0.5 (5.2 / 19.1 s) | — |
| random 3-CNF (`random_*`, `rand5_50`) | 4 | 0 / 4 | multiple (pigeon + random) | **1**: CDCL refutes `random_200_2` (42 s) | — |
| random SAT (`random_sat_*`) | 4 | 4 / 0 | zero | 0 | — |
| exact-4 SAT (`exact4_sat_*`) | 3 | 3 / 0 | zero | **1**: `renamed_84` (CDCL 6.3 s, probSAT 56.8 s) | — |
| ordering (`ordering_40 / 60`, renamed) | 4 | 0 / 4 | one (pigeon) | 0 | — |
| ordering with a predicate dropped | 3 | 3 / 0 | multiple (sat_shape + pigeon) | **3**: CDCL 0.7 / 1.0 / 6.2 s (probSAT 0.7 / 31 / 42 s) | — |
| complete q = 5 (`complete_q5_11`, renamed) | 2 | 0 / 2 | one (pigeon) | **2**: CDCL refutes both in 6.0 s | — |
| weak PHP (`wphp_3_8`, `wphp_4_5`) | 2 | 0 / 2 | one (pigeon) | 0 | — |
| wphp subset (`_4_4`, `_5_4`) | 2 | 0 / 2 | one / zero | 0 | — |
| wphp_{sinz, bubble, commander, order, adder} at n = 64 | 7 | 2 / 5 | one / multiple | **1**: `wphp_bubble_sat_4_64` (CDCL 1.4 s) | **02582 `wphp_sinz_5_64`**: AA1 v7j 10.03 s, v7 7.94 s (AB5: clock edge) |
| sched / sched_subset (k = 4) | 3 | 0 / 3 | multiple (pigeon + sat_shape) | 0 | — |

**Totals:**

* decided by a fallback: 12 (9 SAT, 3 UNSAT);
* certified by another recorded run: 1 (02582);
* neither: **29** (11 SAT, 18 UNSAT).

**The 12 fallback decisions name three cheap routes that were mis-ordered or under-budgeted inside the clock:**

* the two `complete_q5_11` refutations (CDCL 6.0 s);
* `wphp_bubble_sat_4_64` (CDCL 1.4 s);
* the `ordering_drop_pred` models (CDCL 0.7–6.2 s).

In the policy these sources reach CDCL only after the pigeon / sat-shape routes have used most of the 10 s.

## Two concrete challenges

**SAT: shaped-Hall SAT, a = 400, noise rate 1 and 2** (`sat_400_1_0 / 1_1 / 2_0 / 2_1`; 2,389–2,790 clauses):

* **Bottleneck:** neither CDCL (120 s) nor adaptive probSAT (120 s) finds a model. At rate 0.5 probSAT needs 5–19 s, and at a = 200 under 1 s. The search space is the perfect matchings of a 400-vertex bipartite graph inside many noise constraints. X151's matching-restricted search found none, and X160's breakout weights reach the rate-0.5 models but stall at rate ≥ 1.
* **Next source test:** on fresh V54 instances (a = 400; rates 0.5, 1, 2; 5 seeds each), measure probSAT / CDCL time to model against the noise rate, plus a two-phase method: solve the noise constraints first and repair the matching by augmenting paths. The rate at which the time explodes is the bottleneck to name.

**UNSAT: the ordering principle, n = 40 / 60** (`ordering_40`, `_renamed_40`, `_60`, `_renamed_60`; 60,880 / 208,920 clauses):

* **Bottleneck:** CDCL does not refute them in 120 s, although the ordering principle has polynomial-size resolution refutations (O(n³) lines). Here the clause count alone (O(n³)) makes every propagation pass expensive in pure Python. AA11 puts them in the pigeon cell, and the pigeon routes decline.
* **Next source test:** a recognizer for the ordering-principle shape (antisymmetry, transitivity, "every element has a smaller one") that emits the standard inductive refutation, checked by RUP on the source. Measure fresh n = 20 … 80, renamed and with one clause dropped (SAT) as controls.

## Files

* Code: `experiments/claude_ab8_complement.py`
* Results: `experiments/results/ab8-complement/run.jsonl`, `run.json`
