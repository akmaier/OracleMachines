# X42: perturbed and permuted renamings are refused (negative control for X36)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task X42.

## Setup

* **Base.** A V88 renaming (key `x42`) of V72's order PHP(3, 16). X36's `transport` produces a certificate for it.
* **Edits.** Ten seeded edits per kind (seed 42042):
  * **perturb:** flip the sign of one literal in one clause. This gives a different instance.
  * **permute:** swap the names of two variables throughout. This gives an isomorphic instance, but not a pure sign flip of the generator.
  * **shuffle:** permute the clause order. The instance is unchanged.
* **Per edit.** Run X36's `transport`. If it returns a certificate, check it on the edited bytes. For the perturbations, also decide satisfiability independently with V89 (60 s slice) and check any model on the bytes.
* **Command:** `python3 -m experiments.claude_x42_refusal_control`

## Result

| kind | n | declined | stage | certificates produced | truth (perturb) |
|---|---|---|---|---|---|
| none (base) | 1 | 0 | — | 1 (valid) | UNSAT by construction |
| perturb | 10 | **10** | inconsistent sign pattern (recovery) | 0 | **SAT 4** (models checked), unknown 6 (CDCL at 60 s) |
| permute | 10 | **10** | variables differ position by position (recognition) | 0 | — |
| shuffle | 10 | **10** | variables differ position by position (recognition) | 0 | — |

## Findings

* **No certificate was produced for any edited input: 0 / 30.**
  * That includes the 4 perturbations that make the instance satisfiable.
  * A single flipped literal makes some variable both "flipped" and "kept" across its occurrences, so recovery stops before any certificate is built.
* **Each check catches its kind of edit.** Sign-flip recovery catches perturbations. The position-by-position comparison catches any change of variable names or clause order.
  * The latter is also a limitation: semantically harmless edits (shuffles, and isomorphic permutations) are refused too. That is conservative, so it is sound but incomplete.
  * X46 (shuffle recovery) addresses the shuffle case.
* **Byte confirmation was never needed here.** Every rejection happened earlier, at recognition or recovery.

## Files

* Code: `experiments/claude_x42_refusal_control.py`
* Result: `experiments/results/x42-refusal-control/run.json`
