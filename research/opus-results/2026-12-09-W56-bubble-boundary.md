# W56: bubble proof, the boundary lines

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W56.
This completes W49's written argument.

* **Tracer:** [`experiments/claude_w56_bubble_trace.py`](../../experiments/claude_w56_bubble_trace.py).
  It replays unit propagation on the hole-0 problem (local clauses plus the
  verifier's counter plus earlier lines) for each boundary line, and logs
  every implied literal with its clause.
* **Traces:**
  [`trace_k2_n4.txt`](../../experiments/results/w56-bubble-boundary/trace_k2_n4.txt)
  and [`trace_k3_n3.txt`](../../experiments/results/w56-bubble-boundary/trace_k3_n3.txt).
  Every boundary line ends in CONFLICT.

## The boundary lines: L(l, l, l′) for l′ ≤ l < k

Assume t[l][l] and ¬W(l, l′). The argument has three claims.

### Claim A: the counter refutes impossible thresholds by itself

**Statement.** For j > i, unit propagation derives ¬t[i][j] from the
counter alone.

**Proof by induction on i.**

* **i = 0:** the units (¬t[0][j]) for j ≥ 1.
* **i > 0:** the clause (¬t[i][j] ∨ t[i−1][j] ∨ t[i−1][j−1]) has
  j > i − 1 and j − 1 > i − 1. Both of its other literals are false, so
  ¬t[i][j] follows.

### Claim B: t[l][l] forces x₀, …, x_l

**Proof by descending induction.**

1. t[i][i] together with ¬t[i−1][i] (Claim A) gives x_i, via
   (¬t[i][i] ∨ t[i−1][i] ∨ x_i).
2. It also gives t[i−1][i−1], via
   (¬t[i][i] ∨ t[i−1][i] ∨ t[i−1][i−1]).
3. At the bottom, t[0][0] gives x₀.

The trace for k = 2 shows exactly this: t[1][1] gives x₁ and t[0][0], and
then x₀.

### Claim C: forward propagation sets W(l, l′)

* **W(l, l′) depends only on x₀, …, x_l.**
  * Pass p's running maximum after step s, mx(p, s), is computed from the
    values at positions 0 … s + 1 of pass p.
  * Those come from positions 0 … s + 2 of pass p − 1, and so on down to
    the inputs x₀ … x_{s+p+1}.
  * With j = s + p + 1 ≤ l, that is a prefix of x₀ … x_l.
  * The boundary wire W(p, p) = mn(p − 1, 0) depends on x₀ … x_p.
* **Every wire in that cone is set true by forward propagation.** The
  upward clauses are (¬a ∨ mx), (¬b ∨ mx) and (¬a ∨ ¬b ∨ mn). With every
  input in the cone true, each comparator's mx and mn follow in creation
  order.
* **So W(l, l′) is set true,** which contradicts the assumption.
  * Its minimal-model value, [Σ_{i≤l} x_i ≥ l′ + 1], is 1, since all
    l + 1 inputs are true and l′ ≤ l.
  * This is the step where W(l, l′) gets the value true.

The trace's L(1, 1, ·) lines show it: x₀ and x₁ give mx(p0, s0), and x₀ and
x₁ give mn(p0, s0).

## The s = 0 steps

These are the generic lines L(i, l, l′) with i = l′ + 1. There, the
comparator's input a is the boundary wire W(l′, l′). W49's generic argument
needs ¬a to imply ¬t[i−1][·]; it gets this from the lemma
L(i−1, ·, l′) = L(l′, ·, l′).

* If that lemma's first index equals its threshold (l = l′), it is
  exactly a boundary line, proved above, and it occurs earlier in the list.
* If l > l′ = i − 1, then t[i−1][l] is false by Claim A, so the step is
  immediate.

So the s = 0 steps need nothing beyond the boundary lemmas.

## Result

**W49 + W56 give a complete written RUP argument** for the bubble family:

* L(i, l, l′) = (¬t[i][l] ∨ W(i, l′)) with the structural wire map;
* M(i) = (¬t[i][k]);
* the empty clause.

This holds for all k and n, with O(k²m) proof lines and an O(|F|)
certificate. It agrees with the machine checks for k = 2 … 5 (W44 / W49).

**Status by encoding:**

| encoding | status |
|---|---|
| Sinz (W42) | proven |
| totalizer (W43) | proven |
| bubble (W44 / W49 / W56) | proven |
| commander (W46) | explicit invariants with searched constant-size gadgets |
