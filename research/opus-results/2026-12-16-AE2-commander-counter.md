# AE2: A commander-aligned counter (new verifier v12, 'group' counter; v1–v11 unchanged) admits a structural hole proof for commander holes. It certifies AC15's W5C UNSAT at n = 32 / 48 / 64, where the frozen union times out, with v12 verifying in 1.5 / 3.7 / 6.2 s. Hole proofs are valid for k = 2–5 at every size tried (4,089 lines at n = 64) and are rejected at capacity k ± 1 (24 / 24). The SAT sibling is rejected by the global count

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE2.

## The counter (`verifier/verify_certificate_v12.py`)

oracle-cert-12 kind capacity_hall is v4's capacity_hall (same pigeons / holes / references / global count), with one more counter a hole may name: **'group'**, with a `group_size` g. The hole's literals are cut into consecutive groups of g, and fresh registers are added:

| registers | meaning | clauses |
|---|---|---|
| q[h][s] | ≥ s of group h | (¬q[h][s] ∨ ⋁T) for every T ⊆ G_h with \|T\| = \|G_h\| − s + 1 |
| p[h][s] | ≥ s among groups 0 … h; p[0] = q[0] | v4's tree-node clauses (¬p[h][s] ∨ A[i] ∨ B[j]) with A = p[h − 1], B = q[h], i + j = s − 1 |
| root | — | unit (p[last][c + 1]) |

**Soundness.** Setting every register to whether its count is reached satisfies all counter clauses whenever at least c + 1 literals are true. A RUP refutation of local + counter therefore proves "at most c", exactly as for v4's counters (the argument is in the file's docstring). References additionally require the same counter kind and group size. Every other format is delegated to v11.

## The proof (`experiments/claude_ae2_commander_counter.py`)

**Commander's structure.** V72.enc_commander groups the hole into chunks of k + 2. It has group registers c_h[j] (upward from every j-subset), running sums R_h[j] (upward: prev, c, and (prev, c) → R) and the unit ¬R_last[k + 1]. The proof uses v12's group counter with g = k + 2:

1. **Group lemmas** Q(h, s) = (¬q[h][s] ∨ c_h[s]). Each is derived from the group's own clauses (≤ 7 literals, ≤ 126 encoding plus ≤ 35 counter clauses) by V89 refuting them with the units q, ¬c. Every learned line is emitted widened by Q's two literals, so it is RUP relative to the hole and counter. Then Q itself is emitted.
2. **Running sums.**
   * h = 0: (¬p[0][s] ∨ R_0[s]).
   * h ≥ 1: AD3's chain for the node (A = prefix p[h − 1] / R_{h−1}, B = group q[h] / c_h): L(h, s, i) = (¬p[h][s] ∨ R_h[s] ∨ R_{h−1}[i]), then G(h, s) = (¬p[h][s] ∨ R_h[s]).
3. **Close.** p[last][k + 1], G(last, k + 1) and ¬R_last[k + 1] give the empty clause.

The commander construction is asserted equal to V72's clauses.

**Results file:** `run.json` `7cebeeec…`.

## Result

**Single holes** (m = kn + 1; proof checked by RUP against local + group_at_least, which is v12's check):

| k | n = 8 | n = 16 | n = 32 | claimed at k ± 1 |
|---|---|---|---|---|
| 2 | 69 lines, 3 ms | 133, 7 ms | 261, 11 ms | rejected (×6) |
| 3 | 136, 9 ms | 274, 11 ms | 558, 25 ms | rejected (×6) |
| 4 | 265, 14 ms | 532, 30 ms | 1,081, 83 ms | rejected (×6) |
| 5 | 489, 43 ms | 1,005, 108 ms | 2,050, 232 ms | rejected (×6) |

Building the proofs takes 3 ms – 0.98 s, dominated by the per-group CDCL lemmas. Proof size is linear in the hole.

**Whole W5C certificates** (k = 5, commander; carrier hole 0 plus n − 1 signed references; same bytes as AC15's sources):

| n | sibling | bytes | proof lines | build | v12 | verify CPU |
|---|---|---|---|---|---|---|
| **32** | UNSAT | 2.9 MB | 2,050 | 0.93 s | **✓** | 1.48 s |
| **48** | UNSAT | 6.9 MB | 3,071 | 1.96 s | **✓** | 3.69 s |
| **64** | UNSAT | 12.8 MB | 4,089 | 3.36 s | **✓** | 6.19 s |
| 32 | SAT (m = kn) | 2.9 MB | 2,019 | 1.06 s | rejected: capacities not below #pigeons | 1.49 s |

At load ≈ 21.

## Reading

* **AE2's claim holds.** With a counter aligned to commander's groups, commander holes get a structural, checkable proof: linear in the hole, about 2,000 lines at n = 32, checked in < 1 s per hole (0.23 s at k = 5, n = 32). AC15's W5C family, outside every current fixed-budget scheme from n = 32, is certified at n = 32, 48 and 64.
* **Applied to AC15's exclusion:** W5C UNSAT is no longer outside every scheme that *exists*. It is outside the frozen union only because the union has no route that recognizes commander groups and emits these certificates. For canonical bytes the groups come straight from the literal order. For renamed bytes, a recovery like AE7's (here, of the group / running-sum structure) is the remaining step.
* **The pattern generalizes,** following AD3 / AE1 / AE2: give the verifier a counter shaped like the encoding (tree for totalizer, groups for commander), and the hole proof becomes a structural chain plus small gadget lemmas.

## Files

* Verifier: `verifier/verify_certificate_v12.py` (new; v1–v11 unchanged)
* Proof and runs: `experiments/claude_ae2_commander_counter.py`
* Results: `experiments/results/ae2-commander-counter/run.json`
