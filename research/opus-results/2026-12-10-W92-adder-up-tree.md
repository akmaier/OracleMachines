# W92: W89's adder certificates without solver calls

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W92.

* **Code:** [`experiments/claude_w92_adder_up_tree.py`](../../experiments/claude_w92_adder_up_tree.py)
* **Command:** `python3 -m experiments.claude_w92_adder_up_tree`
* **Output:** [`run.json`](../../experiments/results/w92-adder-up-tree/run.json)

## Derivation

W89 derived each node lemma L(N, v, u) = (¬R_N[v] ∨ S_N ≠ u) by CDCL on a
gadget. The argument underneath runs as follows.

* **Fixing child A fixes child B.** Assume R_N[v] and S_N = u, and fix
  child A's value to a. Unit propagation through the gates, from bit 0
  upward, then fixes B = u − a.
* **Then a conflict follows.** Three clauses clash:
  * the totalizer clause of the split (a, v − 1 − a);
  * the child lemma L(A, a + 1, a);
  * the child lemma L(B, v − a, u − a).
* **No branch remains open.** Values a > u conflict by the same
  propagation.

**Construction.** The resolution tree over the children's bits is built
directly:

* For a target clause C and a partial assignment σ of the children's bits,
  emit C ∨ ¬σ if unit propagation implies it. The check uses the
  verifier's own RUP engine on the hole's problem plus the lines emitted
  so far.
* Otherwise branch on the next bit, emit both children, then emit
  C ∨ ¬σ, which is RUP from the two.
* At the root, the empty clause is built by the same branching over the
  root bits.

**No solver call and no search beyond unit propagation.** Branches close
as early as propagation allows. A branch that never closed would raise an
error; none did.

## Results

The standalone verifier checks every certificate. The rebuilt encoding
equals V72's clause for clause; this is asserted.

| k | n | **W92 lines** | W89 lines (gadget CDCL) | build CPU | verify CPU |
|---|---|---|---|---|---|
| 1 | 8 | 107 | 66 | 0.00 s | 0.01 s |
| 1 | 64 | 1,555 | 653 | 0.11 s | 0.66 s |
| 1 | 128 | 3,531 | — | 0.28 s | 2.9 s |
| 2 | 8 | 513 | 257 | 0.03 s | 0.03 s |
| 2 | 64 | 6,845 | 2,419 | 0.69 s | 1.7 s |
| 2 | 128 | 15,337 | — | 2.0 s | 7.1 s |
| 3 | 8 | 1,282 | 688 | 0.08 s | 0.07 s |
| 3 | 64 | 17,922 | 6,584 | 2.2 s | 3.4 s |
| 3 | 128 | 40,962 | — | 6.1 s | 13.8 s |

`run.json` has n = 16 and 32 as well.

* **All 15 certificates verify** (k = 1–3, n = 8–128), with no solver
  call.
* **1.6–2.8 times the lines of W89's gadget proofs.** The resolution trees
  include branches that a CDCL proof shortcuts.
* **Lines per hole literal grow slowly,** from 11.9 to 27.4 for k = 1 and
  n = 8 → 128. The trees branch over the children's bit widths, which grow
  with log m. That fits roughly m log m; it is not proved.
* **For k = 1, W87's hand-written derivation is shorter still:** 777 lines
  at n = 64, against 1,555 here. It uses the sequential counter and
  exploits the unit structure of k = 1.

## Reading

* Every encoding family treated today now has a **solver-free, verified,
  polynomial certificate:**
  * commander (W63 / W70);
  * at-most-one through UP-exclusivity (W66);
  * binary through XOR (W82);
  * adder at k = 1 (W87) and at k = 2–3 (this task);
  * the generic UP-k-exclusive case (W78).
* The totalizer certificates via the tree counter (W90) still use gadget
  CDCL. The same tree construction should apply there and was not run.
