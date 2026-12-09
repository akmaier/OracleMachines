# W43: polynomial certificates for weak PHP under the totalizer encoding

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W43.

* **Code:** [`experiments/claude_w43_totalizer_proof.py`](../../experiments/claude_w43_totalizer_proof.py).
* **Output:** [`run.json`](../../experiments/results/w43-totalizer-proof/run.json).
* **Replay:** `python3 -m experiments.claude_w43_totalizer_proof`.

## Statement

For k ≥ 1 and n ≥ 1, take F = `V62.wphp(k, n, UNSAT, 'totalizer')`, with
m = kn + 1 pigeons and n holes. **F has a `capacity_hall` certificate,
using the verifier's tree counter, that `verifier/verify_certificate.py`
accepts.**

* One hole carries a RUP proof of O(k²m) = O(k³n) lines.
* The other n − 1 holes cite it by `ref`.
* The total size is O(k³n²), which is O(|F|): every hole's local clauses
  are listed once, as they are in F.

## Setup

**Encoder.** V62's totalizer builds a balanced tree over the hole literals.

* A leaf's register list is [x].
* An inner node with child registers RA (|RA| = p) and RB (|RB| = q) has
  registers R[1..min(p+q, k+1)], where R[l] means "at least l of the
  node's leaves".
* Upward clauses: (¬RA[i] ∨ ¬RB[j] ∨ R[i+j]) for 1 ≤ i + j ≤ |R|. Terms
  with index 0 are omitted.
* The root gets the unit (¬R_root[k+1]).

**Verifier counter.** `tree_at_least` builds the **same tree**: same split,
same literal order, same register lengths, registers T.

* Downward clauses: (¬T[n] ∨ TA[i+1] ∨ TB[j+1]) for i + j + 1 = n. Terms
  beyond a child's length are omitted.
* The unit (T_root[k+1]).

## Lemmas

The lemmas are added per inner node, bottom-up, for each level l = 1 … |R|:

* Q(p) = (¬T[l] ∨ R[l] ∨ RA[p]) for p = 1 … min(l, |RA|);
* L(l) = (¬T[l] ∨ R[l]);

then the empty clause.

For leaves, T and R coincide, so the leaf lemmas are trivially true.

## Each line is RUP

The child lemmas L_A and L_B are available.

### Q(p)

Assume T[l], ¬R[l] and ¬RA[p]. For p ≥ 2, Q(p−1) gives RA[p−1].

* **Case l − p + 1 ≤ |RB|.**
  1. The encoder clause (¬RA[p−1] ∨ ¬RB[l−p+1] ∨ R[l]) gives
     ¬RB[l−p+1]. For p = 1 the clause is (¬RB[l] ∨ R[l]).
  2. L_B gives ¬TB[l−p+1].
  3. The verifier clause (¬T[l] ∨ TA[p] ∨ TB[l−p+1]), the split with
     i = p − 1, gives TA[p].
  4. L_A gives RA[p]. Conflict.
* **Case l − p + 1 > |RB|.** The verifier clause omits its TB term, so it
  gives TA[p] directly; then RA[p]. Conflict.

### L(l)

Assume T[l] and ¬R[l]. Let p* = min(l, |RA|); Q(p*) gives RA[p*].

* **If p* = l:** the encoder clause (¬RA[l] ∨ R[l]) conflicts.
* **Otherwise p* = |RA| < l, so l − p* ≤ |RB|.**
  1. The encoder clause (¬RA[p*] ∨ ¬RB[l−p*] ∨ R[l]) gives ¬RB[l−p*].
  2. L_B gives ¬TB[l−p*].
  3. The verifier clause for the split i = p*, (¬T[l] ∨ TB[l−p*]), has its
     TA[p*+1] term omitted. It gives TB[l−p*]. Conflict.

### Empty clause

The verifier unit T_root[k+1] and L_root(k+1) give R_root[k+1], which
contradicts the encoder unit. R_root has k + 1 registers because m > k.

### References and size

* **References.** As in W42, every hole's local clauses come from the same
  encoder call in the same order, so `ref` is accepted.
* **Size.**
  * There are m − 1 inner nodes.
  * Each needs Σ_{l ≤ |R|} (min(l, |RA|) + 1) ≤ (k+1)(k+2) lines, so the
    proof has O(k²m) lines.
  * Each node has at most (k+1)² encoder clauses, so a hole's local
    clauses total O(k²m) literals, and n holes give O(k²mn) = O(k³n²).
  * Those are exactly F's encoder clauses, so the certificate is O(|F|).

∎

## Machine check

The certificates built by the code are checked by the unchanged standalone
verifier with `counter: tree`. All 8 are **verified**.

| k | n | m | proof lines | bytes | V74 (W32): lines / bytes | verify CPU |
|---|---|---|---|---|---|---|
| 2 | 8 | 17 | 98 | 13,527 | 111 / 13,297 | 0.005 s |
| 2 | 16 | 33 | 198 | 54,803 | 215 / 54,199 | 0.015 s |
| 2 | 32 | 65 | 398 | 226,340 | 423 / 224,743 | 0.064 s |
| 2 | 64 | 129 | 798 | 983,398 | 839 / 980,007 | 0.27 s |
| 3 | 8 | 25 | 184 | 25,249 | 195 / 24,725 | 0.010 s |
| 3 | 16 | 49 | 372 | 106,776 | 379 / 105,500 | 0.034 s |
| 3 | 32 | 97 | 748 | 443,028 | 747 / 439,725 | 0.13 s |
| 3 | 64 | 193 | 1,500 | 1,909,442 | 1,483 / 1,901,619 | 0.54 s |

The proof lines grow linearly in n: 98 → 798 and 184 → 1,500 over an 8×
increase in n. They are within ±12 % of V74's searched proofs.

## Status

Sinz (W42) and totalizer (W43) are proven. Bubble and commander remain open
as proofs; W32 measured them with the same growth.
