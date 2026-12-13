# AA5: direct successor enumeration replaces Y11's 4^s table with Θ(t²) propagations; polynomial in input bytes for both the truth-table and a compact adder encoding (decision and SAT witness)

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA5.

## Setup (`experiments/claude_aa5_reachable_table.py`; Y11 unchanged)

* **Family.** Y11's chain G(s, t, R): t gadgets out = in + 1 + c (mod 2^s), x₀ = 0, end x_t ∉ R.
* **Two encodings of the same gadget:**
  * **table:** Y11's explicit truth-table gadget (`Y11.build` unchanged), with 2s·2^s clauses per layer;
  * **adder:** a ripple adder for out = in + 1 + c:
    * bit 0: out₀ = ¬(in₀ ⊕ c), carry₁ = in₀ ∨ c;
    * bit b > 0: out_b = in_b ⊕ carry_b, carry_{b+1} = in_b ∧ carry_b;
    * the last carry is dropped.

    That is 7s clauses and s − 1 carry variables per layer.
* **Direct successor enumeration.** For every v ∈ S_{j−1} and c ∈ {0, 1}, the layer's **original clauses** are unit-propagated with in = v and c fixed, using occurrence lists built once per layer. A full output without conflict is the successor. Work per level: 2·|S_{j−1}| propagations.
* **Checks on every run:**
  * S_j = {j, …, 2j} mod 2^s at every level (closed form);
  * verdict = (S_t ⊄ R) against the closed-form truth;
  * for SAT, a model glued backwards from the successor links and checked against every clause of the CNF.
* **Dense comparison.** Y11's dense rule (4^s conditioned CDCL solves) was run for s ≤ 7 on the table encoding.
* **Sizes:**
  * s = 1–7 with t = s and t = 2s;
  * s = 10, 12, 16 with t = 32, 64, adder only, since the table input would exceed about 0.4 M clauses;
  * each size with R = reachable set minus one endpoint (SAT) and R = the whole reachable set (UNSAT).
* **Run:**
  * **command:** `python3 -m experiments.claude_aa5_reachable_table`;
  * **base:** `2e9a3baa`.
* **Results files:**
  * `run.jsonl` sha256 `9e07998a…28f3`;
  * `run.json` sha256 `1c74a578…afd`.

## Result: 68 / 68 runs correct

All closed forms, verdicts and models are correct, and the dense rule agrees on every s ≤ 7 run.

| s, t | input bytes (table / adder) | reachable max | propagations | direct CPU (table / adder) | dense table: solves / CPU |
|---|---|---|---|---|---|
| 4, 8 | 22,402 / 2,427 | 9 | 72 | 7.1 / 1.2 ms | 256 / 0.06 s |
| 5, 10 | 81,898 / 3,946 | 11 | 110 | 29 / 2.0 ms | 1,024 / 0.66 s |
| 6, 12 | 269,500 / 6,137 | 13 | 156 | 113 / 3.6 ms | 4,096 / 6.7 s |
| 7, 14 | 850,928 / 8,760 | 15 | 210 | 362 / 4.9 ms | **16,384 / 66.2 s** |
| 10, 64 | — / 66,082 | 65 | 4,160 | — / 133 ms | (4^10 ≈ 10⁶) |
| 16, 64 | — / 113,749 | 65 | 4,160 | — / 214 ms | (4^16 ≈ 4.3 × 10⁹) |

* **Reachable states are exactly min(2^s, j + 1) per level,** and the propagation count is exactly 2·Σ_{j<t} min(2^s, j + 1), i.e. 4,160 at t = 64.
* **The dense table's cost is independent of t and grows as 4^s:** 66 s at s = 7. The direct route costs 0.36 s there on the table encoding and 4.9 ms on the adder encoding.

## Bounds, counting state representation, construction and checking

Let N be the input size in bytes (or clauses), and L the clauses per layer: L = Θ(s·2^s) for the table encoding, Θ(s) for the adder.

* **Recognition and construction.**
  * Splitting clauses into layers by their latest variable is O(N).
  * Occurrence lists are O(L·s) per layer.
  * A state is an s-bit integer, O(s) space each.
* **Enumeration.**
  * There are 2·Σ_j |S_{j−1}| ≤ 2t(t + 1) propagations.
  * Each propagation visits each layer clause at most once per falsified literal, O(L·s).
  * Total O(t²·L·s). Since t·L ≤ N and s ≤ N, this is **O(N²·s) ⊆ O(N³)**. With the |S_j| ≤ 2^s cap it is also O(t·2^s·L·s).
* **Checking.** A SAT model is checked against all N clauses in O(N). The verdict on UNSAT is the inclusion S_t ⊆ R, O(t·s) given the sets.
* **So deciding G and producing a checked SAT witness is polynomial in the input bytes for both encodings.**
  * For the **table** encoding even Y11's dense table is polynomial, since 4^s ≤ (2^s)² ≤ N². That is why Y11 found its cost "explodes" only relative to t.
  * For the **adder** encoding (N = Θ(t·s)), the dense table is 4^s, exponential in N once s ≫ log t. Direct enumeration stays O(t²·s²), which is O(N²·s).
* **What is not shown: a polynomial UNSAT certificate on the adder encoding.**
  * Y11's refutation emits lemmas ¬[x_j = w] for every w ∉ S_j: Θ(t·2^s) lemmas of Θ(2^s) lines each. That is polynomial for the table encoding and exponential in N for the adder.
  * A polynomial refutation there would need interval-style lemmas (j ≤ x_j ≤ 2j while 2t < 2^s), in X117's lexicographic bound-clause form: O(s) clauses per level, each RUP over the adder gates.
  * That construction was not built here, so for UNSAT on the adder encoding only the decision is polynomial, not yet the certificate.

## Consequence

* **The table compresses to the reachable states:** Θ(t²) propagations on the original clauses instead of 4^s solves. The verdict and the SAT witness are then polynomial in input bytes for both encodings, measured up to s = 16, t = 64.
* **The remaining gap is a certified refutation of polynomial size for compact (adder) gadgets.** The natural candidate is X117's bound-clause technique applied per level.

## Files

* Code: `experiments/claude_aa5_reachable_table.py`
* Results: `experiments/results/aa5-reachable-table/run.jsonl`, `run.json`
