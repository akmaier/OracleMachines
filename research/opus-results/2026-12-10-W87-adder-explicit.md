# W87: adder certificates without solver calls

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W87.

* **Code:** [`experiments/claude_w87_adder_explicit.py`](../../experiments/claude_w87_adder_explicit.py)
* **Command:** `python3 -m experiments.claude_w87_adder_explicit`
* **Output:** [`run.json`](../../experiments/results/w87-adder-explicit/run.json)

W86 derived each top-down lemma T(N) by CDCL on N's gadget. **Here every
line is written explicitly.**

## Derivation

Node N = add(A, B), where A is the longer input, has one gate per
position i:

* inputs A_i, B_i (if i < |B|) and carry-in c_i (if i ≥ 1);
* output S_i and carry-out c_{i+1};
* the last carry is N's top output bit.

**Facts:** S_N[i] is false for every i ≥ 1. At the root these come from
the comparator; below the root they come from the parent's lines.

Going down from the top position, the carry-out is false. At the top it is
N's own top bit; below it, it was derived one step earlier.

* **xor2 / and2 with inputs u, v.** S = u ⊕ v is false and u ∧ v is false,
  so u = v = 0.
  * (¬u) is RUP. With u true, the and2 clause (¬u ∨ ¬v ∨ carry) gives ¬v.
    Then the xor2 clause (¬u ∨ v ∨ S) gives S, a conflict.
  * (¬v) follows symmetrically.
* **xor3 / majority with inputs u, v, w.** All three are false.
  * (¬u) is RUP. With u true, the majority clauses (¬u ∨ ¬v ∨ z) and
    (¬u ∨ ¬w ∨ z) give ¬v and ¬w, since z is false. The xor3 clause then
    gives S, a conflict.
  * The others follow symmetrically.
* **Lines emitted:** (¬A_i), (¬B_i) and (¬c_i) for each i ≥ 1. The line
  (¬c_i) is the next lower position's false carry-out.
* **Position 0:** the false carry-out c_1 and the and2 clause give
  (¬A_0 ∨ ¬B_0) as RUP.
* **A position without a gate,** where S_i is A_i itself, needs no line.

**Unchanged from W86:** the bottom-up lemmas U(a, N) = (¬x_a ∨ S_N[0]) and
W66's 2m + 1-line finish.

**Size.**

* At most 3 lines per bit plus 1 per node, so O(m) for T over the whole
  tree, because node widths sum to O(m).
* O(m log m) for U.
* **No solver call anywhere.**

## Results

The standalone verifier checks every certificate. The rebuilt encoding
equals V72's clause for clause; this is asserted for every n.

| n | clauses | **W87 lines** | W86 lines (gadget CDCL) | certificate | verify CPU |
|---|---|---|---|---|---|
| 8 | 1,105 | **78** | 79 | verified | 0.01 s |
| 32 | 20,161 | **360** | 381 | verified | 0.20 s |
| 64 | 82,945 | **777** | 828 | verified | 0.68 s |
| 128 | 337,153 | **1,674** | 1,787 | verified | 3.1 s |
| 256 | 1,360,897 | **3,595** | — | verified | 18.9 s |

`run.json` also has n = 16.

* **All 6 certificates verify,** up to n = 256 (1.36 million clauses).
* **The explicit derivation is slightly shorter than W86's,** by 1–6 %.
* **Lines per hole literal** go from 8.7 at n = 8 to 14.0 at n = 256,
  consistent with m log m.
* **Status of the boundary encodings:** both of W68's boundary encodings
  now have explicit, verified, solver-free polynomial certificates:
  * binary through XOR: O(m²) (W82);
  * adder: O(m log m) (this task).
