# W49: written RUP argument for the bubble family (partial)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W49.

* **Family and code:** W44 part 2,
  [`experiments/claude_w44_bubble_proof.py`](../../experiments/claude_w44_bubble_proof.py).
* **Machine check at k = 4, 5:**
  [`run.json`](../../experiments/results/w49-bubble-written/run.json).

**Status.** Partial:

* the generic lines and M(i) are argued below;
* the boundary lines at i = l are machine-checked only.

## Machine check at k = 4, 5

The family is unchanged, and the standalone verifier is unchanged.

| k | n | m | proof lines | verified | CPU |
|---|---|---|---|---|---|
| 4 | 8 | 33 | 344 | yes | 0.03 s |
| 4 | 16 | 65 | 696 | yes | 0.09 s |
| 4 | 32 | 129 | 1,400 | yes | 0.37 s |
| 5 | 8 | 41 | 617 | yes | 0.04 s |
| 5 | 16 | 81 | 1,257 | yes | 0.16 s |
| 5 | 32 | 161 | 2,537 | yes | 0.62 s |

With W44, the family is now verified for **k = 2 … 5**, with n up to 64
for k ≤ 3 and up to 32 for k = 4, 5.

## Structure

**Comparators.** Pass p, step s compares cur[s] and cur[s+1]. It creates mx
(placed at s + 1) and mn (placed at s), with the clauses (¬a ∨ mx),
(¬b ∨ mx) and (¬a ∨ ¬b ∨ mn).

**Wire map.**

* W(j, p) = mx(p, j − p − 1) for j ≥ p + 1;
* W(p, p) = mn(p − 1, 0);
* W(0, 0) = x₀.

In the minimal model, W(j, p) = [Σ_{i ≤ j} x_i ≥ p + 1].

**Inputs at step s of pass p.**

* a = cur[s], the pass's running maximum, which is W(i − 1, p) for
  i = s + p + 1;
* b = cur[s+1], which is x_i for p = 0, and otherwise the mn wire that
  pass p − 1 left at position s + 1.

**Lines.** For each i: L(i, l, l′) = (¬t[i][l] ∨ W(i, l′)) for l′ ≤ l < k
and i ≥ l; then M(i) = (¬t[i][k]); then the empty clause.

## RUP arguments

### Generic L(i, l, l′), i > l

Assume t[i][l] and ¬W(i, l′).

1. The two max clauses of W(i, l′)'s comparator give ¬W(i − 1, l′) and
   ¬b.
2. **If l > l′:** L(i − 1, l, l′) gives ¬t[i − 1][l]. The counter clauses of
   t[i][l] then give x_i and t[i − 1][l − 1]. The monotone links
   L(i − 1, l − 1, p) give W(i − 1, p) for all p ≤ l − 1, including
   W(i − 1, l′). Conflict.
3. **If l = l′:** L(i − 1, l, l) gives ¬t[i − 1][l]. The counter gives x_i
   and, for l ≥ 1, t[i − 1][l − 1]. The monotone links give W(i − 1, p) for
   every p < l.
   * The min wires along position i then fire in turn. Pass 0's min wire
     needs W(i − 1, 0) and x_i. Pass p's needs W(i − 1, p) and pass
     p − 1's min.
   * This makes b true, conflicting with ¬b.
   * For l = 0, b = x_i directly.

### M(i), i ≥ 1

Assume t[i][k].

1. M(i − 1) gives ¬t[i − 1][k].
2. The counter gives x_i and t[i − 1][k − 1].
3. The monotone links give W(i − 1, p) for every p < k.
4. The min-wire chain then reaches pass k's input at position i, which sets
   pass k's running maximum.
5. Pass k's max clauses (¬a ∨ mx) carry it to the last pass-k wire,
   cur[n − 1 − k], which the encoder's unit makes false. Conflict.

### Empty clause

The unit t[m − 1][k] contradicts M(m − 1).

## The gap

**L(i, l, l′) at i = l**, the case where all of x₀ … x_l must be true, and
the first steps of each pass (s = 0, where a = W(p, p) is a min wire of
the previous pass).

Here the counter's lower-index clauses, such as (¬t[l][l] ∨ t[l−1][l] ∨ x_l),
do not propagate by the reasoning above. The verifier still accepts every
such line for k ≤ 5. So unit propagation does find a path, presumably
through the units (¬t[0][j]) and earlier lemmas, but it has not been traced
and written down.

Until that is done, bubble stands at **machine-checked for k ≤ 5**, not
proven for all k.
