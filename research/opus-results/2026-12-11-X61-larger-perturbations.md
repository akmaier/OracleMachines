# X61: perturbed holes at n = 96, 128 (pair-first at larger n)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X61 (SAT witness, after X53).

## Design (`experiments/claude_x61_larger_perturbations.py`)

* **Instances.** One-literal perturbations (X24's procedure, seed 61061) of X6's adder and mto siblings (capacity 2, m = 2n) at n = 96 and 128, 20 per (family, n): 80 instances.
* **Class of the perturbed hole** (on its component):
  * *forced:* the empty set is infeasible and none of 10 sampled single pigeons fits.
  * Otherwise by the share of 40 seeded random pairs that are feasible: *symmetric* (all), *near-closed* (some), *closed-pairs* (none).
* **Solvers:**
  * X53's worker cold (RLIMIT_CPU 10 s), seed `pair`; if that fails, seed `any` in a second cold process.
  * If neither mode solves it, V89 CDCL with a 600 s slice.
* **Checking.** Models are checked by `verify_model`.

## Result

| family, n | pair-first SAT (checked) | max CPU | CDCL UNSAT | undecided (pair / any time out, CDCL 600 s budget) |
|---|---|---|---|---|
| mto 96 | **20 / 20** | 2.6 s | 0 | 0 |
| mto 128 | **20 / 20** | 4.8 s | 0 | 0 |
| adder 96 | **16 / 20** | 6.8 s | 3 (forced holes) | 1 (forced) |
| adder 128 | **0 / 20** | — | 0 | 20 (15 symmetric, 3 near-closed, 2 forced) |

* **0 invalid models.** All 56 solved instances were solved by the `pair` seed; the `any` seed solved none here.
* **mto scales:** 40 / 40 at n = 96 and 128 within 4.8 s.
* **adder 96:** 16 / 20 at 6.4–6.8 s.
  * 3 of the 4 others are **UNSAT** (CDCL), each with a forced hole whose component is itself unsatisfiable. That is a fourth case beyond X53's taxonomy: the perturbation kills the hole, so no seed can help.
  * The fourth (forced) stays undecided.
* **adder 128 hits the clock by scale, not by perturbation type.** Even with symmetric perturbed holes, pair-first does not finish within 10 s.
  * Pair-first is about 1 CDCL call per pigeon on a hole component whose size grows with m. It took 6.4–6.8 s at n = 96, so about 9 s plus parsing is expected at n = 128.
  * CDCL also fails in 600 s. So these 20 instances remain undecided.
* **Class mix:** 64 symmetric, 8 near-closed, 7 forced, 1 closed-pairs. The near-closed / forced shares are similar to X24 / X53 at n ≤ 64.

## Consequence

* **X53's seed modes carry over to n = 128 for mto and to n = 96 for the adder.** No invalid model appeared, and forced holes can mean UNSAT.
* **The binding limit at adder n = 128 is pair-first's per-pigeon oracle cost.**
* **Candidate:** an incremental oracle (one solver per hole, with assumptions instead of a fresh CDCL call per query). This would make pair-first's cost about linear in the number of pigeons with a small constant.

## Files

* Code: `experiments/claude_x61_larger_perturbations.py`
* Result: `experiments/results/x61-larger-perturbations/run.json`; instances and models in `files/` (not committed)
