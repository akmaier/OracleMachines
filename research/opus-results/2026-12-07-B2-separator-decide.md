# B2 — Deciding across a verified small separator: positive controls and the archive exclusion

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`; follows [B1](2026-12-06-B1-separators.md),
  which counted zero.
* **Command (~25 min, mostly the two baselines at 10 s each):**
  `python3 -m experiments.claude_b2_separator_decide`
* **Code:** [`experiments/claude_b2_separator_decide.py`](../../experiments/claude_b2_separator_decide.py).
* **Budget:** ten CPU seconds per arm per input; recognition and every
  message are charged to the new arm.

## Why positive controls

B1 found **no** separator of size ≤ 2 among the 61 non-selector misses. Their
primal connectivity equals the minimum degree, between 4 and 13. **The
structural condition excluding the archive is $\kappa\ge4$.** To test the
decision machinery itself, B2 builds controls with $\kappa\le2$ at the
archive's sizes.

## Controls

`control(seed, n, sep, repeat)`:
* two random 3-CNF sides on private variables, at clause/variable ratio 4.0
  per side;
* joined only through a separator $S$ of size `sep` (1 or 2): a quarter of
  each side's clauses have one literal replaced by an $S$-literal;
* with `repeat=True` the second side is a shifted copy of the first, the
  repeated-component case.

The grid is $n\in\{32,64,100\}$, sep ∈ {1, 2}, repeat ∈ {no, yes}, seeds
0–3, canonical and signed 612383: **96 inputs**, of which 80 are SAT and 16
UNSAT by Z3.

## New arm

1. **Recognition** from the raw CNF: articulation points, else a balanced
   two-variable separator by exhaustive pair search.
2. **Components** of the primal graph minus $S$.
3. **Reuse only through a checked bijection.** The order-preserving map of
   two components' sorted private variables, fixing $S$, must map one clause
   set **exactly** onto the other, signs included.
4. **Exact messages.** For each assignment of $S$ and each distinct
   component, the component's SAT/UNSAT status under that assignment, from a
   small complete DPLL; messages are cached.
5. **Decision.**
   * *SAT:* an $S$-assignment with every component SAT; the union of
     component models, mapped back through the bijection for reused
     components, is checked on **all original clauses**.
   * *UNSAT:* every $S$-assignment has a refuted component; each entry of the
     refutation table is re-checked by Z3.

## Results

| n | sep | repeat | inputs (SAT/UNSAT) | new arm decides | max new CPU s | messages computed / table rows (max) | reuse hits | router portfolio | block-forest join |
|---:|---:|---|---|---:|---:|---|---:|---|---|
| 32 | 1 | no | 8 (6/2) | 8 | 0.007 | 4 / 4 | 0 | 8 decided | 8 decided |
| 32 | 1 | yes | 8 (6/2) | 8 | 0.007 | 4 / 4 | 4 | 8 decided | 8 decided |
| 32 | 2 | no | 8 (6/2) | 8 | 0.036 | 8 / 8 | 0 | 8 decided | 8 decided |
| 32 | 2 | yes | 8 (8/0) | 8 | 0.027 | 8 / 8 | 4 | 7 decided, 1 declined | 7 decided, 1 declined |
| 64 | 1 | no | 8 (6/2) | 8 | 0.015 | 4 / 4 | 0 | 1 decided, 7 declined | 1 decided |
| 64 | 1 | yes | 8 (6/2) | 8 | 0.016 | 4 / 4 | 4 | 8 declined | 8 declined |
| 64 | 2 | no | 8 (8/0) | 8 | 0.252 | 8 / 8 | 0 | 1 decided | 1 decided |
| 64 | 2 | yes | 8 (6/2) | 8 | 0.279 | 8 / 8 | 4 | 6 decided | 6 decided |
| 100 | 1 | no | 8 (8/0) | 8 | 0.009 | 4 / 4 | 0 | 8 at budget | 8 declined |
| 100 | 1 | yes | 8 (6/2) | 8 | 0.024 | 4 / 4 | 4 | 4 at budget, 4 declined | 8 declined |
| 100 | 2 | no | 8 (6/2) | 8 | 1.093 | 8 / 8 | 0 | 5 at budget, 1 decided | 1 decided |
| 100 | 2 | yes | 8 (8/0) | 8 | 1.191 | 8 / 8 | 4 | 6 at budget, 2 decided | 1 decided |

**Union summary**

| verdict | inputs | new arm | baseline union (router ∪ forest) | overlap | combined | new only |
|---|---:|---:|---:|---:|---:|---:|
| SAT | 80 | **80** | 34 | 34 | 80 | 46 |
| UNSAT | 16 | **16** | 8 | 8 | 16 | 8 |

* **Every decision is correct:** each model lifts to the original clauses and
  each refutation-table entry is re-checked by Z3. No timeouts; at most
  1.2 CPU s per input, including recognition.
* **Peak storage** is $2^{|S|}\times$ (distinct components) messages: at most
  8 entries plus component models.
* **Reuse fired on all 24 canonical repeated-copy inputs**, one hit each,
  halving the messages that had to be computed. **Under the signed shuffle it
  never fired:** 0 of 24. The checked bijection is order-preserving on sorted
  labels, and a signed renaming destroys that order. The copy is still
  correctly *decided*, just without reuse. A presentation-invariant
  component isomorphism with signs is needed; that is part of B3.

## Interpretation

* **The machinery works whenever a small separator exists.** On every
  $\kappa\le2$ control at 32–100 variables, both verdicts are decided within
  budget. The existing portfolio fails on most of the 64- and 100-variable
  controls.
* **The gain comes from the decomposition, not from new reasoning.**
  Component messages are computed by complete DPLL on components of about
  $n/2$ variables. The rule turns one hard instance into $2^{|S|}$ easier ones
  but stays exponential in component size in the worst case. The structural
  gain is the separator, plus the reuse when copies are recognized.
* **The archive is excluded by connectivity.** Its 61 misses have
  $\kappa\ge4$, and no separator of size ≤ 2 exists. A separator of size $k$
  would need $2^k$ message rows per component, so $\kappa$ between 4 and 13
  would mean between 16 and 8,192 rows. More importantly, B1 also found the
  minimum cuts are as large as the minimum degree. So any cut of size
  $\kappa$ isolates a single variable and gives no useful decomposition.
  That last point is measured only through $\kappa=\delta$; cut balance at
  size $\kappa$ was not checked.

## Limits

* The controls are generated with an explicit separator, so their recognition
  is easy by construction. Random sides at ratio 4.0 make most of them SAT
  (80/96).
* Reuse is checked only through order-preserving bijections, so it is
  presentation-dependent, as shown above.
* The local solver is generic DPLL. A structural local solver (B3/B4) would
  be needed for growing components.

## December 7 review

The frozen rule omits clauses whose variables all lie on the separator from its component messages. On `[(1,), (1,2), (1,3)]` it tries the wrong boundary value and the source-model check aborts. Adding `(-1,)` also triggers the assertion on an UNSAT source. All submitted B2/B4 panel verdicts are scoped to their tested clauses. R1 covers the general boundary condition and saved refutations.
