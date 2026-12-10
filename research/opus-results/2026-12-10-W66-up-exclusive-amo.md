# W66: weak PHP under binary and product at-most-one

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W66.

* **Code:** [`experiments/claude_w66_up_amo_php.py`](../../experiments/claude_w66_up_amo_php.py)
* **Command:** `python3 -m experiments.claude_w66_up_amo_php`
* **Output:** [`run.json`](../../experiments/results/w66-up-amo-php/run.json).
  The certificates (15 MB) regenerate deterministically and are not
  committed.

## Theorem

**Definition.** An at-most-one encoding E over x_0 … x_{m−1} is
*UP-exclusive* if, for every p, unit propagation on E plus the unit x_p
sets every other x_i false.

**Claim.** If every hole of PHP(m = n + 1, n) is encoded by a UP-exclusive
E, one hole carries a RUP refutation of 2m + 1 lines and the other holes
reference it. Certificate size is therefore O(|F|).

**Proof.** The verifier's sequential counter at c = 1 has the variables
t[p][0] and t[p][1]. For p = 0 … m−1 the lines are:

* A(p) = (¬t[p][0] ∨ x_0 ∨ … ∨ x_p);
* B(p) = (¬t[p][1]);

followed by the empty clause.

* **A(0) and B(0)** are counter clauses.
* **A(p):** its negation and (¬t[p][0] ∨ t[p−1][0] ∨ x_p) give t[p−1][0],
  which falsifies A(p−1).
* **B(p):** B(p−1) and the two counter clauses give x_p and t[p−1][0]. By
  UP-exclusivity, x_0 … x_{p−1} become false, which falsifies A(p−1).
* **End:** the counter's unit t[m−1][1] and B(m−1) give the empty clause.

**The encodings are UP-exclusive.**

* **Binary:** x_p fixes every bit. Each x_i with i ≠ p differs from p in
  some bit j, so its clause (¬x_i ∨ ±b_j) becomes ¬x_i.
* **Product:** x_p fixes its row and its column. The pairwise row and
  column clauses falsify the other rows and columns. Every other x_i then
  loses its row or its column clause.
* **Bimander:** pairwise clauses inside the group, bits across groups.
* **Sinz:** the register chain.

Each hole was also checked mechanically.

## Results

* PHP(n + 1, n) with n = 8–128, originals.
* Capacity route (V81) and CDCL (V89) at 10 CPU s each.
* Standalone verifier, unchanged.

| encoding | n | clauses | proof lines | UP-exclusive | verified | verify CPU | capacity route | CDCL |
|---|---|---|---|---|---|---|---|---|
| binary | 8 | 297 | 19 | yes | yes | 0.002 s | 0.003 s | timeout |
| binary | 128 | 132,225 | 259 | yes | yes | 0.97 s | 1.0 s | timeout |
| product | 8 | 201 | 19 | yes | yes | 0.003 s | 0.004 s | timeout |
| product | 128 | 48,641 | 259 | yes | yes | 0.47 s | 0.44 s | timeout |
| bimander | 128 | 123,905 | 259 | yes | yes | 0.86 s | 1.1 s | timeout |
| Sinz | 128 | 49,153 | 259 | yes | yes | 0.35 s | 0.54 s | timeout |

* **All 20 certificates verify** (4 encodings × n = 8, 16, 32, 64, 128),
  each with exactly 2m + 1 proof lines.
* **CDCL times out on all 20**, already at n = 8.
* **The capacity route already decided every instance**, in ≤ 1.1 s. So
  W66 adds no new decisions. It adds the all-size proof: the explicit
  certificate needs no capacity search, and its size is linear.
* W68 tests the theorem on held-out encodings and at its boundary. W69
  generalises it to at-most-k.
