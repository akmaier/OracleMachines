# W82: certificates for a non-UP-exclusive at-most-one (partial)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W82.

* **Code:** [`experiments/claude_w82_xor_layer_proof.py`](../../experiments/claude_w82_xor_layer_proof.py)
* **Command:** `python3 -m experiments.claude_w82_xor_layer_proof`
* **Output:** [`run.json`](../../experiments/results/w82-xor-layer-proof/run.json)

## Binary through XOR: done

**Encoding (W68's boundary case).** Pigeon i uses one pair (y1_j, y2_j)
per bit j:

* if bit j is 1: (¬x_i ∨ y1 ∨ y2) and (¬x_i ∨ ¬y1 ∨ ¬y2), i.e.
  y1 ⊕ y2 = 1;
* if bit j is 0: (¬x_i ∨ y1 ∨ ¬y2) and (¬x_i ∨ ¬y1 ∨ y2), i.e.
  y1 ⊕ y2 = 0.

The encoding is not UP-exclusive, and W66's 2m-line proof is rejected.

### Lemmas

For each pair of positions a < b, let j be the lowest bit in which a and
b differ.

* **P1(a, b) = (¬x_a ∨ ¬x_b ∨ y1_j)** is RUP. With y1_j false, one of a's
  bit-j clauses becomes the unit y2_j and one of b's becomes ¬y2_j, since
  their bits differ.
* **P2(a, b) = (¬x_a ∨ ¬x_b)** is RUP. With P1, y1_j is true, and the
  other clause of each pair again forces y2_j both ways.

With all pairwise exclusions present, the hole is UP-exclusive. W66's
2m + 1 lines then finish it.

**Size.** 2·C(m, 2) + 2m + 1 lines on one hole; the other holes reference
it. That is O(m²) against an O(n·m·log m) formula: polynomial, not linear.

### Results

The standalone verifier checks every certificate.

| n | clauses | proof lines (= formula) | certificate | verify CPU | capacity route (W68) |
|---|---|---|---|---|---|
| 8 | 585 | 91 | verified | 0.005 s | 0.014 s |
| 16 | 2,737 | 307 | verified | 0.02 s | 0.04 s |
| 32 | 12,705 | 1,123 | verified | 0.12 s | 0.24 s |
| 64 | 58,305 | 4,291 | verified | 0.83 s | 1.65 s |
| 128 | 264,321 | 16,771 | verified | 7.3 s | **timeout** |

* **The explicit certificate reaches n = 128, where the route's search
  times out.** CDCL fails at every n (W68).
* Verification grows about 9 times per doubling of n, roughly O(m²) lines
  times the cost of each RUP check. n = 256 would be at the edge of a
  10 s budget.

## Adder at k = 1: open

**Checked:** a pairwise exclusion (¬x_a ∨ ¬x_b) is **not** RUP for V72's
adder. Two true inputs leave the XOR and majority gates undetermined
while the other inputs are unknown.

**Observed, not proved:** the long clause (¬x_a ∨ ¬x_b ∨ ⋁_{others} x) is
RUP, because with every input fixed, unit propagation evaluates the adder
exactly. That clause has m literals, and eliminating the other inputs
naively is exponential.

**What is needed** is a polynomial derivation by lemmas over adder
subtrees, for example "x_a → the subtree sum is nonzero". It is not
written. **The row is Partial for this reason.**
