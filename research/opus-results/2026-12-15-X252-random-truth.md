# X252: the threshold random 3-CNF residual is almost entirely UNSAT (72 / 73; 1 SAT), and mostly not hard. Bare V89 CDCL refutes 69 / 72 in ≤ 10 s (median 2.4 s) and 63 in ≤ 6 s; with the RUP check (median 3.8 s, max 40 s) 49 / 72 fit 10 s. The residual is the clock share the plan gives CDCL / v67 plus the in-process proof check, not search difficulty

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X252.

## Setup (`experiments/claude_x252_random_truth.py`, base `5e371ac3`)

**Inputs:** every random3 source that the panel's candidate left uncertified on X225 / X228 / X237 / X239 / X240 / X243 (3-job run) / X250. That is 73 sources, mostly n = 165–195 at ratio 4.26, plus a few at 4.0; bytes hash-checked.

**Method:** offline, with no clock, each source in a fresh process, 3 at a time:
1. X160's adaptive probSAT for 300 s;
2. if no model, V89 CDCL (the solver behind v67's step and the CDCL fallback) for 300 s.

**Checks:**
* models: verify_model on the original bytes;
* refutations: verify_certificate.check_rup on the normalised source, with the CPU recorded.

**Results files:** `run.jsonl` `0e9bf596…`, `run.json` `d7214ecd…`.

## Result

**Verdicts:**
* 72 UNSAT: CDCL, every RUP proof accepted;
* 1 SAT: X243's random3__190_14, probSAT in 0.5 s, model verified;
* 0 open, 0 rejected.

**The UNSAT 72:**

| | CDCL CPU | RUP check CPU | CDCL + check |
|---|---|---|---|
| median | 2.4 s | 3.8 s | 6.2 s |
| max | 20.9 s | 40.1 s | — |
| within 6 s | 63 | | |
| within 10 s | 69 | | 49 |
| within 20 s | 71 | | 65 |

Proof length: median ≈ 9,100 lines.

**The SAT one** (X243 random3__190_14) needed 0.5 s of probSAT. v7k20's probSAT-first step has 0.3 s, and the later 2 s probSAT step was dropped in X233, so it narrowly fell through.

## Reading

* **The random residual is a clock-allocation problem.** In the plan these sources reach CDCL only through v67's slice or the fallback, after:
  * probSAT 0.3 s;
  * w8 up to 1.5 s;
  * v67's own steps;
  * the gates.

  Each certificate's RUP check also runs in process (median 3.8 s here).
* **What would certify most of them:**
  1. **Give CDCL the clock early on random-gate UNSAT-looking sources.** At ratio ≥ 4.2, most are UNSAT. Bare CDCL plus its check fits 10 s for 49 / 72.
  2. **A cheaper certificate check.** E.g. trim the proof before the check (X54 trim): the check is the larger half of the cost.
* **Next rows (added):**
  * **X257:** a random-gate CDCL-first plan with X54 trimming, measured against v7k22 on these 73 and on W6's random-gate sources;
  * **X258:** probSAT-first at 0.6 s instead of 0.3 s, which would have caught the one SAT source; its cost needs a W6 check.

## Files

* Code: `experiments/claude_x252_random_truth.py`
* Results: `experiments/results/x252-random-truth/run.jsonl`, `run.json`
