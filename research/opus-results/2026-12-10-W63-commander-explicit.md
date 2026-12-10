# W63: commander certificates without search

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W63.

* **Code:** [`experiments/claude_w63_commander_explicit.py`](../../experiments/claude_w63_commander_explicit.py)
* **Command:** `python3 -m experiments.claude_w63_commander_explicit`
* **Output:** [`run.json`](../../experiments/results/w63-commander-explicit/run.json)
* The certificates (115 MB) are not committed. They regenerate
  deterministically into `experiments/results/w63-commander-explicit/certs/`,
  as W46's do.

W46 obtained each group step by CDCL on a constant-size gadget. **Here every
line is written down, and the argument holds for all k and n.**

## Setting

This is V72's commander at-most-k encoding, as in W46.

* **Groups:** G_h = x_s … x_e, of size at most k + 2.
* **Commanders:** c_i for i = 1 … min(k + 1, |G_h|), with
  (¬x_S ∨ c_i) for every i-subset S.
* **Registers:** R_h[l] for l = 0 … k, with three clause types:
  * (¬R_{h−1}[l] ∨ R_h[l]);
  * (¬c_{l+1} ∨ R_h[l]);
  * (¬R_{h−1}[l−i] ∨ ¬c_i ∨ R_h[l]) for 1 ≤ i ≤ l.
* **Final unit:** (¬R_last[k]).
* **Verifier's sequential counter:** the variables are t[p][l]. The clauses
  are:
  * (¬t[p][l] ∨ t[p−1][l] ∨ x_p);
  * (¬t[p][l] ∨ t[p−1][l] ∨ t[p−1][l−1]);
  * (¬t[0][0] ∨ x_0);
  * (¬t[0][l]) for l ≥ 1.

**Neither the encoding nor the counter has monotonicity clauses**
(R[l+1] → R[l] or t[p][l+1] → t[p][l]). The lemmas below are shaped to
avoid needing them.

## Lemmas

### The N lemmas

For p ∈ G_h, l = 0 … k, and T ⊆ P = {x_s … x_p} with |T| ≤ l:

  N(p, l, T) = ¬t[p][l] ∨ ⋁_{y ∈ P∖T} y ∨ ⋁_{x ∈ T} ¬x ∨ ⋁_{a = l−|T|}^{l} R_{h−1}[a]

For h = 0 the lemma has no R literals. Read: if exactly T is true in the
group prefix, and at least l + 1 are true up to p, then the prefix before
the group reaches **some** level in [l − |T|, l].

The disjunction over a range of levels, instead of the single level
l − |T|, is what replaces the missing monotonicity.

### Step

Each N(p, l, T) is checked by unit propagation alone. Assume its negation.

* **x_p ∉ T:** N(p−1, l, T) yields ¬t[p−1][l], which falsifies the first
  counter clause.
* **x_p ∈ T:** let T′ = T ∖ {x_p}. N(p−1, l, T′) and N(p−1, l−1, T′) yield
  ¬t[p−1][l] and ¬t[p−1][l−1], which falsify the second counter clause.
  * Their R ranges, [l−|T|+1, l] and [l−|T|, l−1], both lie inside
    N(p, l, T)'s range.
  * l ≥ 1 holds because 1 ≤ |T| ≤ l.

**Base:** N(s−1, l, ∅) is L(h−1, l). For h = 0 and p = 0 the lemma is a
counter clause, or is subsumed by one.

### Group end

The invariant is L(h, l) = (¬t[e][l] ∨ R_h[l]).

* **Leaves:** one leaf per assignment T of G_h, each a RUP check of
  (¬t[e][l] ∨ R_h[l] ∨ "not exactly T").
  * **|T| ≤ l:** under ¬R_h[l], the chain clauses give ¬R_{h−1}[l]. For
    a < l, an (l−a)-subset of T forces c_{l−a}, so the chain clause
    (¬R_{h−1}[a] ∨ ¬c_{l−a} ∨ R_h[l]) gives ¬R_{h−1}[a]. That falsifies
    N(e, l, T).
  * **|T| > l:** an (l+1)-subset of T forces c_{l+1}, hence R_h[l].
* **Tree:** a resolution tree over G_h's literals combines the leaves. Each
  node is RUP from its two children, and the root is L(h, l).

### End

The units t[m−1][k] and L(last, k) and the encoder unit (¬R_last[k]) give
the empty clause.

### Size

For a group of size g ≤ k + 2:

  Σ_{q=1}^{g} Σ_{l=0}^{k} Σ_{z=0}^{min(l,q)} C(q, z) + (k + 1)(2^{g+1} − 1)

summed over the groups, plus 1. **This is linear in m for fixed k**, and
O(m · k · 2^k) in general. Only one hole carries the proof; the others use
`ref`.

## Results

All 15 certificates are checked by the standalone verifier
(`verifier/verify_certificate.py`, unchanged). The `predicted` column is
the formula above.

| k | n | m | clauses | proof lines | predicted | W46 lines | verify CPU |
|---|---|---|---|---|---|---|---|
| 2 | 8 | 17 | 769 | 555 | 555 | 47 | 0.02 s |
| 2 | 32 | 65 | 11,905 | 2,175 | 2,175 | 191 | 0.12 s |
| 2 | 128 | 257 | 188,929 | 8,655 | 8,655 | — | 1.5 s |
| 3 | 8 | 25 | 1,713 | 1,861 | 1,861 | 145 | 0.07 s |
| 3 | 32 | 97 | 27,009 | 7,116 | 7,116 | 600 | 0.41 s |
| 3 | 128 | 385 | 432,897 | 28,645 | 28,645 | — | 4.5 s |
| 4 | 8 | 33 | 3,393 | 4,854 | 4,854 | — | 0.24 s |
| 4 | 32 | 129 | 55,553 | 19,974 | 19,974 | — | 1.4 s |
| 4 | 128 | 513 | 893,953 | 80,454 | 80,454 | — | 13.0 s |

`run.json` also has n = 16 and 64.

* **Lines per hole literal are constant in m:** 33.6–33.7 for k = 2,
  72–74 for k = 3 and 147–157 for k = 4. The k = 4 value rises toward the
  full-group value as the share of the partial last group shrinks.
* **Measured counts equal the formula on all 15 instances.**
* **Against W46:** the explicit proof is about 12 times longer (555 lines
  against 47 for k = 2, n = 8). W46's CDCL gadget proofs are shorter but
  come from search. The explicit one needs no solver call at all, and its
  correctness is the argument above.

## Mutation checks

* **Single deletions are not detected.** Deleting one line was accepted at
  all 6 positions tried. A full sweep on k = 2, n = 8 found **554 of 555
  lines individually redundant**.
  * The reason is that unit propagation through a deleted line's own
    premises reaches the same conflict.
  * Example: a missing root L(h, l) is replaced, at its use in group h + 1,
    by its two children.
* **Larger deletions are rejected.** All of these fail with "lemma not RUP":
  * an empty proof;
  * either half removed;
  * a block of N lemmas removed;
  * an inserted false line [1].
* Two prunings also fail on (k, n) = (2, 8), (3, 8), (2, 32) and (4, 16):
  * leaves and roots only;
  * N lemmas and roots only.

So the line kinds are needed as sets. **A minimal subset was not computed.**

## Scope

* The proof covers V72's commander construction exactly: group size k + 2,
  and commanders up to min(k + 1, |G|).
* Other group sizes satisfy the same argument whenever every group has
  commanders up to min(k + 1, |G|). That case was not run.
