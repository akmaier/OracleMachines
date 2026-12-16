# AF9: AE8's open question is settled within equal-function candidates. At k = 3, n = 20 there is no RUP-only map from sinz's prefix counter to bubble's auxiliaries that sends each a(i, j) to a bubble variable with the same least-model function. An exhaustive backtracking search over that space finishes in 0.1 s: 15 nodes, deepest clause 14, (¬v₂ ∨ ¬a(1,1) ∨ a(2,2)). Maps using variables of a different function were not searched

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AF9.

## Method (`experiments/claude_af9_bubble_exhaustive.py`)

**Candidates (AD11 / AE8).** Every sinz auxiliary a(i, j) ranges over the bubble auxiliaries whose least-model function equals th(i, j), "≥ j + 1 of v_0 … v_i". Two exceptions:
* impossible counts map to bubble's forced-false variable;
* a(0, 0) maps to v_0.

**What a valid map must satisfy.** Each mapped sinz local clause must be RUP, in proof order, against the bubble hole, v4's sequential counter and all earlier mapped lines. This is exactly the check the lifted proof undergoes (AE8).

**Search.** Depth-first over the 417 sinz local clauses in order. At each clause it enumerates every candidate combination of its not-yet-mapped auxiliaries and recurses on each one that makes the line RUP, backtracking on failure. The budget was 1,200 s CPU and was not reached.

**Results file:** `run.json` `791a6fb9…`.

## Result

| | value |
|---|---|
| candidates per auxiliary | 1 for 168 auxiliaries; 2 for 7; 3 for 3; 6 for 1; 10 for 1 |
| search | **exhausted**: 15 nodes, 0.1 s CPU |
| deepest clause reached | 14: (¬v₂ ∨ ¬a(1,1) ∨ a(2,2)), i.e. sinz's step "v_2 and ≥ 2 of v_0 v_1 ⇒ ≥ 3 of v_0 … v_2" |
| result | **no map** within equal-function candidates |

The decisive structure: a(1,1) ("≥ 2 of v_0, v_1" = v_0 ∧ v_1) and a(2,2) ("≥ 3 of v_0 … v_2") have few candidates. For every combination of them and of the earlier choices, the mapped ternary is not derivable by unit propagation from the bubble hole, the counter and the earlier lines. Bubble computes "≥ 3" through its second-pass running maximum over first-pass minima, and propagation from v_2 and the first-pass minimum chosen for a(1,1) never reaches it.

## Reading

* **AE8's question is closed negatively for the natural candidate class.** Unlike sinz → order (AC7), sinz → bubble at k = 3 has no RUP-only map of this kind at n = 20. Larger n only adds positions with the same local structure, so the same failure recurs at the first level-2 step.
* **What remains open:**
  * maps sending some a(i, j) to a bubble variable of a different function. AD11's exact necessary condition (lower and upper bounds on the least model) admits some, but the condition is only necessary;
  * maps sending a(i, j) to a literal outside the hole's variables.

  Neither class was searched.
* **Practical route for bubble at k ≥ 3:** a bubble-aligned verifier counter (as AE2 did for commander), or CDCL class proofs (X216).

## Files

* Code: `experiments/claude_af9_bubble_exhaustive.py`
* Results: `experiments/results/af9-bubble-exhaustive/run.json`
