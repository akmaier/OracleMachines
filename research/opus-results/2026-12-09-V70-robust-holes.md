# V70: capacity holes that survive noise

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V70.

* **Code:** [`experiments/claude_v70_robust_holes.py`](../../experiments/claude_v70_robust_holes.py).
* **Fresh held-out panel:** [`manifest.json`](../../experiments/results/claude-v70-robust-holes/manifest.json).
  It has 72 instances (seed 20261270) and was committed in `e8b086c5`,
  before the run.
* **Output:** [`run.json`](../../experiments/results/claude-v70-robust-holes/run.json).
* **Replay (about 45 min):** first
  `python3 -m experiments.claude_v70_robust_holes --freeze` (already done),
  then `python3 -m experiments.claude_v70_robust_holes`.

## Method

V62, V66 and V68 take each hole to be a connected component of the
non-pigeon clauses. In V69, noise 3-clauses merged those components. V70
builds components in two passes:

1. **Through auxiliary variables.** Join variables through clauses that
   contain one.
2. **Through all-negative clauses over pigeon variables only.** A clause of
   length 3 or more joins components only if every pair of its variables
   occurs in at least two such clauses. A subset family repeats every pair;
   a random noise clause almost never does. A clause that would merge two
   components that both carry auxiliaries is also refused.

All-negative binary clauses (conflicts) are listed only inside one
component and never join two. Clauses over pigeon variables only that
contain a positive literal are treated as noise and left out.

`local` is still a subset of the source clauses, so V68's certificate and
checker are unchanged. The certificate stays sound whatever is dropped.
Proofs come from V68: direct counter-against-counter proofs with a CDCL
fallback, reused across isomorphic holes.

**Process disclosure.** I designed the rule after seeing V69's failures,
and piloted it on V69's seed-0 instances. The first version, which lacked
the pair-repetition test, recovered only 3 of 8. **V69 is therefore not
held-out for V70.** The held-out test is the fresh panel. It uses V69's
generator with a new seed and was frozen before the full run.

## Results (10 CPU s each; 0 wrong; **0 certificates on SAT inputs**)

| panel (UNSAT) | V70 | V66 | V48 dispatch |
|---|---|---|---|
| **fresh, noise 0 / 1 / 2** (12 each) | **12 / 12 / 12** | — | 9 / 9 / 10 |
| V69, noise 0 / 1 / 2 (not held-out) | 12 / 12 / 12 | 12 / 0 / 0 | 8 / 10 / 8 |
| V62 encoded capacity (59) | 55 | 50 | 10 |

* **Held-out:** 36 of 36 on the fresh panel, at most 2.0 s each. V48
  decides 28. All 36 SAT controls of the fresh panel are decided by V48
  (CDCL), and none gets a capacity certificate.
* **Regression on V62's panel:** 55, against V68's 56. The lost instance is
  `sched_subset_2_400`. Some machines there have degree exactly k + 1 = 3,
  so their subset family is a single clause, whose pairs occur only once.
  The rule refuses it, and that hole is lost.

## Open edge

A one-clause subset family looks exactly like an all-negative noise clause
from the clause alone. One option is to treat a pair seen once as noise
only when it crosses two components that are already complete holes.
Another is to try both and keep whichever certifies. Neither is needed on
the panels except for this one instance.
