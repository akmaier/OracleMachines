# X173: X153's random 3-CNF residual is UNSAT, not a SAT near-miss: all 4 are refuted by CDCL (8.9–71 s) and RUP-checked; across 24 threshold draws every SAT one has a model within 0.5 s, and the cost is all in the UNSAT ones (refutation + check 9–182 s, half within 36 s)

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X173.

## Setup (`experiments/claude_x173_random_residual.py`, base `280ceb00`)

* **Inputs:** X153's uncertified random_0, 3, 4, 7 (n = 200, 852 clauses, ratio 4.26, seed `x153:r:<i>`) and 20 fresh draws from the same generator (seed `x173:r:<i>`).
* **Two runs per input**, 600 s CPU each, each in its own process (4 in parallel):
  * **probsat:** X160's adaptive-weight probSAT (breakout weights, c_b = 2.3), seed `x173:<id>`, with the minimum violated-clause count tracked;
  * **cdcl:** V89's CDCL. Every refutation is checked by v6's RUP checker (v1 semantics) on the input, and every model against every clause.
* **Results files:** `run.jsonl` (`071221a7…`), `run.json` (`76368ad2…`). Per-input hashes are in `run.jsonl`.

## Result: every input resolved, 0 bad models / proofs / errors

| | n | SAT | UNSAT | open |
|---|---|---|---|---|
| X153 residual | 4 | 0 | **4** | 0 |
| fresh draws | 20 | 14 | 6 | 0 |

**SAT (14):**
* probSAT CPU to model: 0.01–0.5 s (median 0.035 s). CDCL also finds all of them, in 1.2–14.5 s.
* **Each SAT draw would already be certified by v7k's probSAT slice.**

**UNSAT (10):**
* probSAT never finds a model in 600 s. On all 10 it reaches 1 violated clause (2 on x173_9) within 0.02–0.24 s and stays there: the typical near-miss of an UNSAT threshold formula.
* CDCL refutes all 10; each refutation is checked by v6.

| input | CDCL (s) | proof lines | v6 check (s) | total (s) |
|---|---|---|---|---|
| x173_3 | 4.44 | 9,164 | 4.90 | 9.3 |
| x173_6 | 5.49 | 10,557 | 5.80 | 11.3 |
| x173_9 | 6.80 | 12,046 | 7.28 | 14.1 |
| x153_0 | 8.92 | 14,202 | 9.44 | 18.4 |
| x173_15 | 15.73 | 19,359 | 20.27 | 36.0 |
| x153_4 | 16.54 | 20,255 | 20.57 | 37.1 |
| x173_10 | 18.68 | 21,019 | 26.03 | 44.7 |
| x173_13 | 19.69 | 21,575 | 25.37 | 45.1 |
| x153_7 | 26.80 | 25,391 | 35.92 | 62.7 |
| x153_3 | 71.16 | 43,373 | 110.92 | 182.1 |

## Reading

* **The residual is not a SAT near-miss.** X153's four uncertified threshold formulas are unsatisfiable, and the other 6 of v7k6's 10 were the SAT (probSAT) and easy UNSAT (v67) ones.
* **The slice that would certify half of the UNSAT draws is about 36 s** of CDCL + check (5 / 10 within 36.0 s). Within the 10 s clock only x173_3 fits (9.3 s).
* **The check costs about as much as the search** (v6 CPU ≈ 1.0–1.6 × CDCL CPU, growing with proof length).
* **Random 3-CNF at the threshold is therefore a CDCL / RUP throughput frontier:** n = 200 UNSAT needs 9–182 s. It is not a structural gap a new certificate kind could close (no symmetry or Hall structure).

## Consequence

* **Gains are possible from one side only: shorter refutations to check.** X54's trim and a core-first relearning could shorten the RUP pass, and a trim is cheap relative to the check when proofs carry many unused lemmas.
* **X182:** measure trim ratio and check CPU on these 10 refutations, and whether trim + check fits inside the time CDCL leaves.
* **The SAT side needs nothing:** every satisfiable threshold draw is solved in ≤ 0.5 s.

## Files

* Code: `experiments/claude_x173_random_residual.py`
* Results: `experiments/results/x173-random-residual/run.jsonl`, `run.json`
