# X190: trying end-clause candidates one at a time lets the blind probing recovery find every s = 3 adder chain (12 / 12, was 0 / 12), at ≤ 0.22 s, with no change elsewhere (AB4 grid 116 / 120 vs 104 / 120; X162's 90 unchanged) and 0 false accepts on 108 perturbations

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X190.

## Change (`experiments/claude_x190_end_candidates.py`, base `5dac1d2a`)

**Cause.** AB4: X184.recover_fast declines every s = 3 adder chain. Its end-clause filter treats every variable set that carries ≥ 2 width-s clauses as an end set. At s = 3, every ripple sum gate (x′ = x ⊕ c: 4 width-3 clauses over 3 variables) is such a set, so the gates are taken out of the propagation body.

**The row's proposed filter does not apply.** "The end set carries no other clauses" does not separate the two: a sum gate's variable set also carries only its own 4 width-3 clauses.

**Instead** (X184's module is unchanged):

* **`recover_one(cnf, E)`:** X184.recover_fast copied verbatim, except that the end clauses are exactly the width-s clauses over the one variable set E.
* **`recover_x190(cnf)`:** the candidate sets E are the variable sets with ≥ 2 width-s clauses.
  * With one candidate, it is identical to X184.
  * Otherwise, sets that are not a parity group (not exactly 2^(s−1) clauses of one negation parity) are tried first, then parity groups, fewer clauses first, at most 8 tries. The first recovery returned wins.

**Soundness is unchanged:** the recovered (s, t, R, map) is used only through X150's certificate or model, checked on the input.

**Results files:**

* AB4 rerun: `ab4/run.jsonl` (`a017d4d2…`), `ab4/run.json` (`21439e27…`);
* `x162.jsonl` (`8ffbc343…`), `perturb.jsonl` (`8511e57a…`), `run.json` (`553ee4f5…`).

## Result

### AB4's 120-source grid (probing replaced, everything else unchanged)

| cell | probing recall before → after | probing CPU max before → after |
|---|---|---|
| **adder / canonical / s = 3** | **0 / 6 → 6 / 6** | (declined) → 0.15 s |
| **adder / random / s = 3** | **0 / 6 → 6 / 6** | (declined) → 0.22 s |
| every other adder cell (s = 2, 4, 5, 6) | 6 / 6 → 6 / 6 | unchanged (± 2 %) |
| table cells | unchanged (s = 6: 4 / 6 each, the 10 s budget) | unchanged |
| **total** | **104 → 116 / 120** | |

* Sources decided by AB4's pipeline stay at 117 / 120. The s = 3 adder chains were already decided by the guarded and syntactic recognizers that run before probing.
* What changes is that the encoding-agnostic route now also covers them. On a renamed chain with non-ripple gates, it is the only route.

### X162's 90 renamed chains (s = 4 … 12; ripple, CLA, carry-select)

* 90 / 90 recovered, parameters right and checked, as with X184.
* None of them has more than one candidate, so the code path is identical to X184. The total CPU (73.1 s vs X184's recorded 93.8 s) differs by machine load only.

### Perturbations (X154's three kinds, 3 seeds each, renamed ripple chains s = 3, 4, 6, t = 4, 16, UNSAT and SAT: 108 sources)

| kind | declined | accepted (certificate / model checks on the perturbed input) | false accept |
|---|---|---|---|
| drop | 34 | 2 | 0 |
| flip | 33 | 3 | 0 |
| add | 8 | 28 | 0 |

**0 false accepts.** Every accepted perturbed source yields a certificate or model that checks on the perturbed formula itself, i.e. the perturbation left a chain whose verdict the recovered structure proves.

* Most accepts are added clauses, which X150's proof or model is still valid under.
* This is the intended behavior of a blind recognizer whose output is always checked: acceptance is never trusted on its own.

## Reading

* **The s = 3 gap in the probing recovery is closed** at ≤ 0.22 s and at no cost elsewhere: one candidate means X184's exact path.
* **The ordering rule rests on an assumption:** the true end set is tried first because a ripple chain's R is not usually a parity group. When R does form one, the chain is found after at most 8 tries (bounded), or declined.

## Files

* Code: `experiments/claude_x190_end_candidates.py`
* Results: `experiments/results/x190-end-candidates/` (`ab4/`, `x162.jsonl`, `perturb.jsonl`, `run.json`)
