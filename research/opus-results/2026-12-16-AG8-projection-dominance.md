# AG8: Local dominance (the SAT form of Kutzkov's pruning) preserves satisfiability but not all models. It preserves the projection onto an interface I exactly when the fixed variable is outside I. With that restriction (projection-aware) it is safe to substitute into any context over I. Without it (naive) it is not: 24–1,340 counterexamples per interface, the smallest being the watch's `x ∨ y` with context `¬x`. On direct SAT search it does not help: on 141 W6 sources, dominance-then-CDCL gains no checked SAT verdict and loses 19 (60 → 41) to the cost of the exact dominance test

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG8.

## The rule and what it preserves

**Dominance.** x = 1 dominates x = 0 in F iff, for every clause C = (¬x ∨ R) of F, the formula ¬R ∧ ⋀_{D = (x ∨ Q) ∈ F} Q is unsatisfiable over the neighbours. In words, no neighbour assignment breaks a clause through x = 1 without also breaking one through x = 0. This is the SAT form of Kutzkov's "flip one variable with its neighbours held fixed" comparison: subset of falsified clauses instead of weight.

**Lemma.** If x = b dominates and σ is a model with x = ¬b, then σ with x flipped to b is a model.

*Proof.* Every D containing the literal x = ¬b-side is satisfied by its Q under σ. If some C through x = b had R false, dominance would give a D with Q false. ∎

| preservation claim | holds? | why |
|---|---|---|
| one model / satisfiability (one global optimum for SAT) | **yes** | the lemma |
| all models | **no** | the flipped models are dropped; e.g. x ∨ y loses (0, 1) |
| projection onto an interface I | **yes iff x ∉ I** | the flip changes only x; if x ∈ I the projection loses x = ¬b |
| substitution of F_reduced for F in any context C with vars(C) ∩ vars(F) ⊆ I | **yes iff x ∉ I** | equivalent to projection preservation; with x ∉ I every clause containing x is F's, so dominance holds in F ∧ C too |

So the claim needs **every pinned boundary to be preserved**. One optimum is enough only for a single, closed formula, never for a reusable fragment.

## Exhaustive check on small interfaces (`experiments/claude_ag8_projection_dominance.py`)

**Fragments.** Built from the 18 width-1 and width-2 clauses over variables {1, 2, 3}: every fragment of ≤ 4 clauses (4,048) plus 20,000 random larger ones, for each rule and each of the six interfaces of size 1 or 2.

**Checks.**
* The rule is applied to fixpoint.
* Projection and satisfiability are compared on every fragment where the rule fires.
* Substitution is tested directly on all contexts of width ≤ 2 over I (4 or 256), for the first 3,000 firing fragments.

**Results file:** `exhaustive.json` `eefe266b…`.

| rule | interface | fragments where it fired | satisfiability changed | projection changed | some context distinguishes |
|---|---|---|---|---|---|
| projection-aware | {1} / {2} / {3} | 23,448 / 23,498 / 23,483 | 0 | **0** | **0** |
| projection-aware | {1,2} / {1,3} / {2,3} | 22,165 / 22,291 / 22,259 | 0 | **0** | **0** |
| naive | {1} / {2} / {3} | 23,699 / 23,667 / 23,682 | 0 | **886 / 675 / 24** | 537 / 396 / 20 |
| naive | {1,2} / {1,3} / {2,3} | 23,648 / 23,653 / 23,638 | 0 | **1,340 / 901 / 697** | 807 / 557 / 416 |

**Claims tested.**
* **True:** satisfiability is preserved by both rules, and projection and substitution are preserved by the projection-aware rule. Zero counterexamples.
* **False:** projection and substitution are preserved by the naive rule.

**First counterexamples (naive rule).**

| interface | fragment | fixings | context | result |
|---|---|---|---|---|
| {1} and {1, 2} | (x₁ ∨ x₂) | x₁ = 1 | (¬x₁) | SAT before, UNSAT after: the watch's control |
| {2} | (x₁ ∨ x₃), (¬x₁ ∨ x₂) | x₂ = 1, x₁ = 1 | (¬x₂) | changed |
| {3} | (x₁ ∨ ¬x₂), (x₁ ∨ x₃), (¬x₁ ∨ x₂) | x₃ = 1 | (¬x₃) | changed |

## Direct SAT search (panel)

**Sources (141).** AG1's 41 complement sources plus 100 random W6 sources (seed `ag8:w6`).

**Arms.** One 10 s CPU slice each:
* **cdcl:** V89 on the source.
* **dom+cdcl:** dominance to fixpoint (exact test, neighbourhoods ≤ 12 variables), then V89 on the reduced formula.

**What counts.**
* SAT counts only if the lifted model satisfies the original bytes.
* UNSAT of the reduced formula is reported but not counted: dominance steps are not RUP, and our verifiers check RUP only.

**Host.** Load 5.4–6.8.

**Results files:** `panel.jsonl` `0105d7c5…`, `run.json` `019c3e12…`.

| | cdcl | dom+cdcl |
|---|---|---|
| checked SAT | **60** | 41 |
| UNSAT reported (not counted for dom+cdcl) | 40 | 30 |
| SAT gains over cdcl | — | **0** |
| SAT losses against cdcl | — | **19** (02583, 02807, 02871, 02787, 01079, 01265, 01366, 00872, 01400, 00869, 02509, 01339, 00825, 00769, 01175, 01347, 02771, 00926, 02735) |
| lifted models rejected | — | 0 |
| wrong answers | 0 | 0 |

The rule fired on 35 / 141 sources, fixing 1–94 variables (median 4).

## Reading

* **For a reusable fragment, preserve every pinned boundary.** That means exactly the projection-aware restriction (never fix an interface variable). Preserving one optimum, as a Max-SAT pruning argument does, is sound for a closed instance and unsound under composition. The smallest witness is the watch's (x ∨ y) with context (¬x).
* **No improvement for direct search here.** The exact test enumerates neighbour assignments, up to 2^12, for every variable on every pass. It fixes few variables (median 4) and costs enough clock to lose 19 SAT decisions that plain CDCL makes.
* **A cheaper syntactic sufficient test,** such as pure literals or clause-subsumption dominance, might break even. Any UNSAT gain would also need a proof format with redundancy steps (PR / SR), which our RUP verifiers do not accept.
* **The preprint's benchmark claims were not checked.** This is a check of the rule's logic and of its use in our portfolio's SAT search.

## Files

* Code: `experiments/claude_ag8_projection_dominance.py`
* Results: `experiments/results/ag8-projection-dominance/exhaustive.json`, `panel.jsonl`, `run.json`
