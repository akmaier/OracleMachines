# W69: UP-exclusivity for at-most-k (generic proof, full run)

Written by Opus (Claude Opus 5.5) on 2026-12-11 for todo.md task W69. The statement and proof are in the module docstring; this doc reports the full run.

## Statement (proved in `experiments/claude_w69_up_k_exclusive.py`)

* **Definition.** An at-most-k encoding E over x_0 … x_{m−1} is **UP-k-exclusive** if, for every k-subset S, unit propagation on E plus S's units sets every other x_i false without a conflict.
* **Theorem.** Then weak PHP's hole problem (E plus the verifier's sequential counter at c = k, with the unit t[m−1][k]) has a RUP refutation of **O(m^k)** lines for fixed k. The other holes reference it.
* **Lines.** The refutation uses three families, then the empty clause:
  * Z(p, l), which uses the counter only;
  * A(p, l, U), indexed by positions and l-subsets, also counter only;
  * E(p, T), which uses the encoding once, at |T| = k − 1.
* **Exact line count.** Σ_p [Σ_{l ≤ min(p, k−1)} C(p+1, l) + Σ_{j<k} C(p, j)] + O(k²), i.e. "predicted lines" below.

## Measured (`python3 -m experiments.claude_w69_up_k_exclusive`; standalone verifier)

* **Exclusivity check:** all k-subsets for n ≤ 16, and 2,000 sampled subsets above that.

| encoding | UP-k-exclusive | certificates verified (k = 2: n = 8 … 64; k = 3: n = 8 … 32) | lines = predicted | largest verify CPU (k = 3, n = 32) | explicit construction at k = 3, n = 32 |
|---|---|---|---|---|---|
| subset (binomial) | yes | **7 / 7** | yes | 24,215 s (6.7 h) | X39's `subsets` mode needs no lines |
| Sinz | yes | **7 / 7** | yes | 9,068 s | W42: 386 lines |
| totalizer | yes | **7 / 7** | yes | 8,981 s | W43: 748 lines; W93 tree |
| bubble | yes | **7 / 7** | yes | 13,451 s | W44 |
| commander | yes | **7 / 7** | yes | 8,384 s | W63: 7,116 lines; W70 |
| order | yes | **7 / 7** | yes | 9,118 s | X31: 389 lines |
| adder | **no** | rejected: 2 tried (n = 8, *lemma not RUP*), the other 5 not attempted | — | — | W112 |

* **42 / 42 certificates verified** for the six UP-k-exclusive encodings. The proof lines equal the predicted count exactly: 323 / 1,155 / 4,355 / 16,899 at k = 2 and 5,573 / 40,521 / 309,137 at k = 3.
* **The adder is not UP-k-exclusive**, and the generic proof is correctly rejected. Its certificates are W89 / W92 / W112.
* **The generic proof is impractical at k = 3, n = 32.** It has 309,137 lines, and verification takes 2.3–6.7 hours per instance, because each RUP step propagates over the whole hole problem. W72 noted the same.
  * The encoding-specific constructions are 40–800× shorter and verify in seconds: W42, W43 / W93, W44, W63 / W70, X31.
  * W78's shorter generic proof (C(m − 1, k) top lines) is the better generic fallback.

## Status

* The theorem is confirmed on all six exclusive encodings, and the line count is exact.
* The run took about 20 hours of verification, almost all of it in the seven k = 3, n = 32 certificates.

## Files

* Code and proof: `experiments/claude_w69_up_k_exclusive.py`
* Result: `experiments/results/w69-up-k-exclusive/run.json`
