# X160: adaptive clause weights let probSAT solve every a = 200 shaped-Hall SAT input and the first a = 400 ones (3 / 14) within 60 s; static matching weights do not help; a = 600 stays open

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X160 (SAT witness).

## Arms (`experiments/claude_x160_weighted_probsat.py`)

* **Weighted probSAT:**
  * pick a violated clause uniformly;
  * flip one of its variables with probability ∝ (1 + break_w)^−2.3, where break_w is the total **weight** of the clauses that would become violated (X109's c_b and ε);
  * incremental break and criticality bookkeeping, as in X109.
* **static4:** the matching block's clauses (X151's recognition) have weight 4, the noise clauses weight 1.
* **adaptive:** all weights start at 1. Every 2,000 flips, every currently violated clause gains +1 (a breakout / SAPS-like rule without smoothing).
* **Inputs:**
  * AA17's 7 residual;
  * X148's 20 fresh (a = 200 / 400, rate 1 / 2);
  * X151's 10 fresh a = 600.
* **Run:**
  * 60 s CPU per run in its own process, 3 jobs;
  * seed `x160:<id>:<arm>`;
  * every model checked against every clause (0 bad models);
  * **command:** `python3 -m experiments.claude_x160_weighted_probsat AA17DIR X148WORK X151WORK`;
  * **base:** `409e4113`.
* **Results files:** `run.jsonl` (`beba7db0…`), `run.json` (`c7afb5eb…`).

## Result

| inputs | n | static4 (60 s) | **adaptive (60 s)** | X148 probSAT (120 s) | X148 CDCL (120 s) | X151 matching search (120 s) |
|---|---|---|---|---|---|---|
| residual a = 200 | 3 | 3 (8.7–57.2 s) | **3** (4.4, 12.6, 20.7 s) | 2 | 1 | 0 |
| residual a = 400 | 4 | 0 | **1** (19.2 s, `sat_400_1_0`) | 0 | 0 | 0 |
| fresh a = 200 | 10 | 7 (0.9–48.9 s) | **10** (0.9–41.9 s; 9 within 15 s) | 8 | 1 | 0 |
| fresh a = 400 | 10 | 0 | **2** (11.1, 34.3 s; both rate 1) | 0 | 0 | 0 |
| fresh a = 600 | 10 | 0 | 0 | — | — | 0 |

* **Adaptive weighting dominates.** It solves 16 of 37 inputs, against 10 for static4. It is the first method in this line to find models at a = 400, which none of X148's probSAT / CDCL or X151's matching search did.
* **Static weighting of the matching block helps on some a = 200 inputs and hurts on others** (e.g. `sat_200_1_1`: 57 s static vs 4.4 s adaptive). It never reaches a = 400.
* **Within the union's 2 s probSAT slice,** adaptive solves only 2 of 13 at a = 200, about what the plain slice gets. Most solutions need 3–40 s, so the one-clock union still leaves them.

## Consequence

* **Clause-weight adaptation is the right local-search ingredient for this family:** its violated noise clauses are few but persistent. Replacing X109's plain probSAT in the slice with the adaptive variant is a low-risk change (same slice, same model check) worth a paired run.
* **a = 400 / 600 remain mostly out of reach in 60 s.** Longer runs or smoothing (true SAPS / PAWS) are the next measurements.

## Files

* Code: `experiments/claude_x160_weighted_probsat.py`
* Results: `experiments/results/x160-weighted-probsat/run.jsonl`, `run.json`
