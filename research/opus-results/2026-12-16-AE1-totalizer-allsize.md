# AE1: AD3's structural totalizer hole proof is valid for every m > k ≥ 1, with an exact line count. Proof by induction over the balanced tree; checked by RUP on 2,055 (k, m) cases (k = 1–6, every m ≤ 300, a stride-37 grid to m = 1,966). All are valid and all match the formula exactly, up to 25,012 lines and ≤ 1.03 s of checking

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE1.

## Statement

**The two constructions** (both split the hole's literals v_1 … v_m the same way at every node: xs[:len // 2] | xs[len // 2:]):

| construction | registers | clauses | root unit |
|---|---|---|---|
| E = V62.enc_totalizer (capacity k) | r_N[t] = "≥ t of N's leaves", t = 1 … min(\|N\|, k + 1) | upward (¬a_i ∨ ¬b_j ∨ r_N[i + j]) | (¬r_root[k + 1]) |
| C = verify_certificate.tree_at_least(lits, k + 1, top) | c_N[s], s = 1 … min(\|N\|, k + 1) | downward (¬c_N[s] ∨ c_A[i] ∨ c_B[s − i]); absent child registers are dropped | (c_root[k + 1]) |

**The proof P.** Bottom-up over the tree; for each inner node N = (A, B) and each s = 1 … |r_N|:
* L(N, s, i) = (¬c_N[s] ∨ r_N[s] ∨ a_i) for i = 1 … min(s, |a|);
* G(N, s) = (¬c_N[s] ∨ r_N[s]);
* finally the empty clause.

**Theorem.** For every m > k ≥ 1, every line of P is RUP with respect to E ∪ C and the earlier lines, so v4 accepts the hole's claim "at most k" with counter 'tree'. Moreover:

  |P| = 1 + Σ_{inner N} Σ_{s=1}^{min(|N|, k+1)} (min(s, min(|A|, k + 1)) + 1).

## Proof

Induction over the tree.

* **Leaves.** Encoding and counter registers are the leaf literal itself, so G(leaf, 1) is a tautology.
* **Inner node N**, assuming G for both children:
  * **L(N, s, 1).** Assume c_N[s], ¬r_N[s], ¬a_1.
    * If |b| ≥ s: C's clause with i = 0, (¬c_N[s] ∨ c_B[s]), gives c_B[s]. G(B, s) gives b_s, and E's clause (¬b_s ∨ r_N[s]) gives r_N[s]. Conflict.
    * If |b| < s: that clause is absent. C's clause (¬c_N[s] ∨ c_A[1] ∨ c_B[s − 1]) with G(A, 1) (c_A[1] → a_1, false) forces c_B[s − 1] and so b_{s−1}, and the argument continues as in the step below.
  * **L(N, s, i + 1) from L(N, s, i).** Here a_i holds by L(N, s, i). C's clause (¬c_N[s] ∨ c_A[i + 1] ∨ c_B[s − i]) with G(A, i + 1) (c_A[i + 1] → a_{i+1}, false) forces c_B[s − i]. G(B, s − i) gives b_{s−i}. E's clause (¬a_i ∨ ¬b_{s−i} ∨ r_N[s]) gives r_N[s]. Conflict.
  * **G(N, s).** From L(N, s, min(s, |a|)): if |a| ≥ s, a_s holds and E's clause (¬a_s ∨ r_N[s]) closes. Otherwise a_{|a|} holds, C's clause with i = |a| gives b_{s−|a|} (this needs s − |a| ≤ |b|, true since s ≤ |N|), and E's clause (¬a_{|a|} ∨ ¬b_{s−|a|} ∨ r_N[s]) closes.
* **Every step is unit propagation**, so each line is RUP.
* **Root.** G(root, k + 1), the unit c_root[k + 1] and ¬r_root[k + 1] make the empty clause RUP.
* **Registers exist.** Both constructions cap at min(|N|, k + 1), so every register named by P exists. ∎

**Line count.** One L line per i ≤ min(s, |a's registers|) plus one G line, for each (N, s), plus the empty clause. This gives the formula. Since |a| ≤ k + 1, |P| ≤ 1 + (k + 2)(k + 1)·(m − 1).

## Check (`experiments/claude_ae1_totalizer_allsize.py`)

| | value |
|---|---|
| cases | 2,055: k = 1 … 6; every m with k < m ≤ 300; m = 301, 338, … , 1,966 (stride 37) |
| valid by check_rup on E ∪ C | **2,055 / 2,055** |
| line count = formula | **2,055 / 2,055** |
| largest proof | 25,012 lines |
| max check CPU | 1.03 s (host load ≈ 19) |

**Results file:** `run.json` `ddf22fc8…`.

## Consequence

For any totalizer-encoded capacity hole, a v4 certificate exists at every size, with a proof of O(k²·m) lines and no search. With signed references (AD3), a whole wphp totalizer formula needs one such proof per hole class. What remains is the recognition side: holes, pigeon order and split order under renaming (AE7).

## Files

* Proof check: `experiments/claude_ae1_totalizer_allsize.py` (uses AD3's construction)
* Results: `experiments/results/ae1-totalizer-allsize/run.json`
