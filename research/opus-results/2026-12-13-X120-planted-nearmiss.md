# X120: naive planted 3-SAT is trivial for probSAT; balanced q-hidden planting gives 1-clause near-misses from n = 400

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X120 (SAT near-miss, after X109).

## Setup (`experiments/claude_x120_planted_nearmiss.py`)

* **naive family.** Planted 3-SAT at clause ratio 4.2:
  * a hidden assignment drawn uniformly;
  * candidate clauses of 3 distinct variables with uniform signs;
  * a candidate is kept iff the hidden assignment satisfies it.
* **qhidden family, added after the naive run.** Every naive instance was solved by probSAT in ≤ 0.16 s, so there was no near-miss. The added family uses balanced q-hidden planting (Jia, Moore and Strain 2005):
  * a candidate with t true literals under the hidden assignment is kept with probability w_t / w₁, where w = (0, 1, 0.6, 0.4) for t = 0 … 3;
  * w₁ = w₂ + w₃ makes each literal's expected sign frequency independent of the hidden assignment;
  * the weights were fixed before the q-hidden run.
* **Sizes:** n = 50, 100, 200, 400, 800, with 5 instances per family, seeds `x120:<n>:<i>` / `x120q:<n>:<i>`, all fresh.
* **Arms:**
  * X109's probSAT with unchanged parameters (c_b = 2.3, ε = 1, seeded `x109:<id>`). The minimum number of unsatisfied clauses is tracked exactly at every flip.
  * V89 CDCL.
  * Each runs in one cold process with RLIMIT_CPU = 10 s, and every model is checked by `verify_model` on the bytes.
* **Run:**
  * **Command:** `python3 -m experiments.claude_x120_planted_nearmiss WORKDIR`
  * **Base:** `0b3a07e9`, with the q-hidden family added before its first run. The naive rows are deterministic and identical to the first run.
  * **Load:** about 20.
* **Results files:**
  * `run.jsonl` sha256 `23df082f…2a11`;
  * `run.json` sha256 `1709695e…0a2b`.

## Result: 0 rejected models; every instance SAT by construction

| n | naive: probSAT / CDCL models (of 5) | naive probSAT CPU | q-hidden: probSAT / CDCL models | q-hidden probSAT min-unsat when missed |
|---|---|---|---|---|
| 50 | 5 / 5 | 0.10–0.11 s | 5 / 5 | — |
| 100 | 5 / 5 | 0.09–0.11 s | 5 / 5 | — |
| 200 | 5 / 5 | 0.11–0.13 s | 5 / 4 | — |
| 400 | 5 / 1 | 0.10–0.13 s | 4 / 0 | **1** |
| 800 | 5 / 0 | 0.13–0.16 s | 2 / 0 | **1, 1, 1** |

* **Naive planting leaks the hidden assignment.** probSAT finds a model on every instance up to n = 800 in under 0.16 s, while CDCL misses 9 of 10 at n ≥ 400. This is the known literal-frequency bias of naive planting.
* **q-hidden is hard for both arms.**
  * probSAT's solve times grow: up to 3.2 s at n = 400 and 5.2 s at n = 800.
  * probSAT misses 1 of 5 at n = 400 and 3 of 5 at n = 800, each time reaching **exactly 1 unsatisfied clause** after 1.4–1.8 M flips.
  * CDCL misses all 10 at n ≥ 400, and 1 of 5 already at n = 200.
* **A near-miss is reported, not certified.** A 1-unsatisfied assignment is a reported near-miss, not a certificate, so it is not counted as a model anywhere.
* **Comparison with W6.** The W6 planted / random misses in X109 stalled at 9–56 unsatisfied clauses. Those instances are therefore harder for probSAT than q-hidden at n = 800 with these weights, or differently generated.

## Consequence

* **Growing-family SAT near-miss.** On balanced q-hidden 3-SAT at ratio 4.2, X109's frozen probSAT certifies up to n = 200 always, and misses from n = 400 at a distance of one clause. CDCL drops out from n = 200–400.
* **Which arm to use.** For a policy, probSAT dominates CDCL on both planted families here, which supports X116's probSAT slice.
* **What would close the gap.** The near-misses suggest more flips, not a different method: a compiled local search, or restarts from the near-miss assignment, could plausibly close them. That was not tested.

## Files

* Code: `experiments/claude_x120_planted_nearmiss.py`
* Results: `experiments/results/x120-planted-nearmiss/run.jsonl`, `run.json`
