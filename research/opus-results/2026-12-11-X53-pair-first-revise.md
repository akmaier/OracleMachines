# X53: pair-first with repeated probes, seed revision, and whole-set seeds

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X53 (SAT witness, after X49).

## Method (`experiments/claude_x53_pair_first_revise.py`; X49 unchanged)

* **Probe:** 3 seeded random 2-subsets per hole; a hole is *asymmetric* if any probe is UNSAT.
* **Seed** (mode `pair`): CDCL on the hole's component, plus "at least 2 occupying literals", plus blocking clauses of pairs already tried.
* **Revise:** if placement fails, block every current seed and draw new seeds, up to 8 rounds (oracle results are cached).
* **Seed mode `any`** (v2, added after the first run's diagnosis): drop the cardinality clauses, and lock the *whole* occupying set of the component's CDCL model. Revision is the same.
* **Rest:** X24's least-loaded, augmenting placement. Models are checked by `verify_model.py`, and each instance runs cold with RLIMIT_CPU = 10 s.
* **Inputs:** X24's 246 (242 SAT, 4 UNSAT) and X49's 23.
* **Commands:** `python3 -m experiments.claude_x53_pair_first_revise` (pair) and `… any`.

## Result

| | X49 | X53 pair (probes 3, revise 8) | X53 any | **pair, then any** |
|---|---|---|---|---|
| X24's 246 (242 SAT) | 238 | **239** (+ mto_32_p10) | 233 | **242 / 242** |
| X49's 23 | 23 | 23 | 20 | **23 / 23** |
| invalid models / models on the 4 UNSAT | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| max CPU | 5.2 s | 6.7 s | 8.5 s | 3.9 s on the instances it solves (pair, plus any where pair fails) |

* **Repeated probes fix X49's probe miss** (mto_32_perturbed10).
* **Seed revision alone does not fix the other 3** (adder_16_p9, adder_32_p5, adder_32_p28), even after 8 rounds.
* **Diagnosis** (enumerated on adder_16_p9 and adder_32_p5; adder_32_p28 behaves the same under seed mode `any`). The perturbed hole admits no occupying set of size 0, 1, 2 or 3:
  * there are 0 feasible pairs of 496 and 2,016;
  * 0 of 200 random triples are feasible;
  * the empty set is infeasible.
  * The flipped literal (e.g. 1641 in (1589, −1641, 1648, 1649) → (…, +1641, …)) forces a gate, so the hole needs a large set. The component's free model has 8–32 true occupying literals.
  * So the instance is SAT only because the other holes have slack, and **a cardinality-2 seed can never fit**.
* **Seed mode `any` solves exactly those 3** (0.6–1.1 s, one round, seed sets of 8–32 pigeons).
  * It loses 9 others, where the forced-pair holes need a pair; a free model gives an arbitrary set.
* **The sequence pair → any solves all 242 SAT instances of X24's panel and all 23 of X49's.** It returns no model on any UNSAT instance, and the longest instance takes 3.9 s in total.

## Consequence

* X24's whole SAT panel is now covered by checked models within 10 s, by one oracle-matching procedure with two seed modes.
* **The perturbed-hole taxonomy has three cases:**
  * symmetric holes need no seed;
  * near-closed holes (few feasible pairs) need a pair seed;
  * forced holes (minimum occupancy above capacity) need a whole-set seed.

## Files

* Code: `experiments/claude_x53_pair_first_revise.py`
* Results: `experiments/results/x53-pair-first-revise/run.json` (pair), `run_any.json` (any)
