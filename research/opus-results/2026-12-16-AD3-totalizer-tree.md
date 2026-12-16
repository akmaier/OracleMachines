# AD3 (claim falsified, better result): Totalizer holes need no extension-variable bridge. Verifier v4's 'tree' counter is built over the same balanced split as the totalizer encoding, so a direct, structural RUP hole proof exists. At X253's size (k = 3, n = 116) it has 2,715 lines, takes 3 ms to build and 0.08 s to check. Whole wphp totalizer certificates verify in v4 up to 5.6 MB in 2.5 s, capacity k ± 1 is rejected (18 / 18), and the SAT siblings are rejected by the global count

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD3.

## The observation

AD3 assumed that, as AC7 / AD11 showed for commander, totalizer auxiliaries mean nothing a sinz-style counter can name, so a RAT-defined bridge would be needed. But v4 checks a hole's claim against a counter of the certificate's choosing, and one choice is 'tree' (`verify_certificate.tree_at_least`).

| construction | split | register direction | register meaning | cap |
|---|---|---|---|---|
| totalizer encoding (V62) | xs[:len // 2], xs[len // 2:] | upward: children's counts imply the parent's | r_N[t]: at least t + 1 of N's leaves | k + 1 registers |
| v4 'tree' counter | the same balanced split | downward: "at least s of N" forces a child split | c_N[s]: at least s of N | up to k + 1 |

The two trees are the same, so every node has a counter register and an encoding register with the same meaning. No new variables are required.

## The proof (`experiments/claude_ad3_totalizer_tree.py`)

The proof works bottom-up over the tree. For every inner node N (children A, B) and every count s that both encodings keep, it emits these lines:

| line | clause | range |
|---|---|---|
| L(N, s, i) | (¬c_N[s] ∨ r_N[s] ∨ a_i) | i = 1 … min(s, \|a\|); a_i is A's encoding register, or A's input literal at a leaf |
| G(N, s) | (¬c_N[s] ∨ r_N[s]) | — |

**Why each line is RUP:**
* **L(N, s, i).** Assume c_N[s], ¬r_N[s] and ¬a_i. The counter's split clause (¬c_N[s] ∨ c_A[i] ∨ c_B[s − i + 1]) is then forced: the child lemmas G(A, i) and G(B, ·) turn c_A[i] into a_i, which is false, and c_B[s − i + 1] into b_{s−i+1}. Together with a_{i−1} from L(N, s, i − 1), the encoding's upward clause (¬a_{i−1} ∨ ¬b_{s−i+1} ∨ r_N[s]) then forces r_N[s], which is false. Conflict.
* **G(N, s).** This follows from L(N, s, s) and the upward clause (¬a_s ∨ r_N[s]).
* **Closing.** At the root, the counter's unit c_root[k + 1] and the encoding's unit ¬r_root[k], with G(root, k + 1), make the empty clause RUP.

Lines are emitted by walking the tree once. Every line is checked by `check_rup` against local + `tree_at_least(lits, k + 1, top)`, which is exactly v4's check for counter 'tree'. The construction is asserted equal to V62.enc_totalizer's clauses.

**Results file:** `run.json` `27b348bc…`.

## Result

**Hole proofs** (lines checked by RUP; 'claimed at' = the same lines checked against a counter for another capacity):

| k | n | m | local clauses | proof lines | build | check | claimed at k − 1 | claimed at k + 1 |
|---|---|---|---|---|---|---|---|---|
| 2 | 20 | 41 | 222 | 247 | 0.3 ms | 5 ms | rejected | rejected |
| 2 | 48 | 97 | 541 | 606 | 0.7 ms | 19 ms | rejected | rejected |
| 2 | 116 | 233 | 1,285 | 1,454 | 1.8 ms | 33 ms | rejected | rejected |
| 3 | 20 | 61 | 414 | 485 | 0.5 ms | 12 ms | rejected | rejected |
| 3 | 48 | 145 | 1,002 | 1,145 | 1.1 ms | 27 ms | rejected | rejected |
| **3** | **116** | **349** | 2,430 | **2,715** | **2.9 ms** | **81 ms** | rejected | rejected |
| 4 | 20 | 81 | 661 | 758 | 1.1 ms | 30 ms | rejected | rejected |
| 4 | 48 | 193 | 1,589 | 1,814 | 1.7 ms | 59 ms | rejected | rejected |
| 4 | 116 | 465 | 3,829 | 4,392 | 5.2 ms | 158 ms | rejected | rejected |

* **Size:** proof lines ≈ local clauses + one line per register, linear in the hole.
* **Wrong capacity:** each rejection is at the first L line whose split clause does not exist at the claimed capacity.

**Whole wphp certificates**, k = 3, totalizer, canonical numbering. Hole 0 carries the proof; the other n − 1 holes are signed references:

| n | sibling | bytes | proof lines | v4 | verify CPU |
|---|---|---|---|---|---|
| 20 | UNSAT | 132 KB | 485 | ✓ | 0.06 s |
| 20 | SAT (m = kn) | 129 KB | 475 | rejected: capacities not below #pigeons | 0.09 s |
| 48 | UNSAT | 867 KB | 1,145 | ✓ | 0.38 s |
| 48 | SAT | 861 KB | 1,139 | rejected (global count) | 0.35 s |
| **116** | **UNSAT** | **5.6 MB** | **2,715** | **✓** | **2.54 s** |
| 116 | SAT | 5.6 MB | 2,707 | rejected (global count) | 2.52 s |

## Reading

* **The row's premise was wrong for totalizer.** The counter choice in v4's skeleton already provides the interface (AC7 / AD8: choose the interface, not the encoding). A totalizer hole proof is a linear-size structural certificate, so no CDCL class compilation is needed and X216's stored totalizer entries are not needed either.
* **Applies to:** any encoding whose registers follow the same balanced split. AD11's commander obstruction still stands, because commander groups do not align with tree_at_least's halving. A commander-aligned counter would need a new verifier version, analogous to X111's column counter.
* **For X253's wphp__totalizer_3_116:** the hole proof costs 3 ms to build and 0.08 s to check. What remains is recognising and ordering the holes in the X75-transformed bytes (X256: 10–13 s), and recognising the split order of each hole's literals under renaming (the encoding's in-order split must match the certificate's lits order).

## Files

* Code: `experiments/claude_ad3_totalizer_tree.py`
* Results: `experiments/results/ad3-totalizer-tree/run.json`
