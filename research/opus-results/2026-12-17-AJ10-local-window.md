# AJ10 / AI9 (proved, computer-checked, all r): For AE9's F2ur, every signed automorphism fixes every boundary variable a_j, x_j for every r ≥ 2 and every row set R (all 4,050). AF10 proved the unit step. The open propagation step is closed by an induction whose steps are each checked exhaustively on a local window of radius 2. The window's content depends only on R and the capped distance to the two ends, so 27 window types per R cover every r, and all 4,050 × 27 checks find no moving map. Counterexample search: full automorphism enumeration at r = 7, 8, 9, 10 finds no boundary-moving automorphism on any R (|Aut| ≤ 2^r)

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md tasks AJ10 and AI9.

## The induction

**F2ur** (AE9). Rows j = 0 … r−1 with variables a_j, x_j, y_j:
* the row set R (AC8's binary clauses over a, x, y) in every row;
* a chain: (a₀), (¬a_j ∨ a_{j+1});
* x chain: (x_{r−1}), (x_{r−2}), (¬x_{j+1} ∨ x_j).

**Unit step (AF10, r ≥ 3).** σ fixes a₀, x_{r−1} and x_{r−2}.

**a-step(j),** for j = 0 … r−2: if σ fixes a₀ … a_j, then σ(a_{j+1}) = a_{j+1}.

**x-step(k),** for k = r−3 … 0: if σ fixes every a and x_{k+1} … x_{r−1}, then σ(x_k) = x_k.

Together these fix every a_j and x_j.

## The local lemma behind each step

Let c be the step's fixed centre (a_j, resp. x_{k+1}) and B = B(c, w) its ball in the primal graph. A global automorphism σ fixing c has four properties:
* it preserves distance from c, so it maps B onto B layer by layer;
* it maps the clauses with all variables in B onto themselves;
* it preserves every literal's full-formula occurrence signature (AC8.sig);
* it fixes the already-fixed literals in B.

So σ restricted to B is one of the maps an exhaustive backtracking search enumerates (`local_move`). If none of them moves the step's target, the step holds.

## Why finitely many checks cover all r

B spans rows within w of c's row. Its variables, clauses, distances, signatures, fixed literals and target depend only on three things:
* R;
* the number of rows below c's row, capped at w + 1 (far: row 0's unit and missing chain clause are invisible);
* the number of rows above, capped at w + 2 (far: the units on rows r−1 and r−2 are invisible).

Each type is realised by the smallest r with those caps. Types realised only at r < 3 occur only at r = 2, which AE9's exhaustive check covers.

With w = 2 there are 27 types per R: a-steps and x-steps over (lower, upper) ∈ [0, 3] × [1, 4].

## Results (`experiments/claude_aj10_local_window.py`)

**The proof run.**

| | result |
|---|---|
| row sets R | 4,050 |
| window types per R (w = 2) | 27 |
| **R closed (no moving local map in any type)** | **4,050 / 4,050** |

**Results files:** `run_w2.jsonl` `aa132073d5f0…`, `run_w2.json` `23b9afbcb43e…`.

**The check is not vacuous.**

| control | result |
|---|---|
| w = 1, 40 sampled R | one R stays open, at an x-step type with 1 row below and 1 above: the radius-1 window is too small |
| y₃ as target at r = 6, 200 sampled R | the local search finds a move on all 7 R where a global automorphism moves y₃; y-only moves are genuine |

**Counterexample search** (AF10.one, full enumeration, all 4,050 R):

| r | boundary-moving automorphisms | capped | max \|Aut\| |
|---|---|---|---|
| 7 | 0 | 0 | 128 |
| 8 | 0 | 0 | 256 |
| 9 | 0 | 0 | 512 |
| 10 | 0 | 0 | 1,024 |

## Status

* **The F2ur conjecture is proved for every r ≥ 2.** The proof combines AF10's unit step, this computer-checked induction, and AE9's exhaustive check at r = 2.
* **AH12's open case is subsumed.** That case was a single a–x / a–y clause mimicking a chain clause, and the two-row look-ahead AI9 asked for is the radius-2 window. No per-sign-pattern hand argument is needed: the check covers every pattern.
* **Trust base:**
  * `local_move`'s exhaustive search, cross-checked by the positive control;
  * AC8.sig;
  * the type-invariance argument above;
  * AF10's unit step.

## Files

* Code: `experiments/claude_aj10_local_window.py`
* Results: `experiments/results/aj10-local-window/run_w2.jsonl`, `run_w2.json`
