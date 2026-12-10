# W88: adder at-most-k for k ≥ 2 — design analysis (partial)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W88.

No experiment was run. This records why W86 / W87's scheme does not carry
over directly, and what a working scheme needs.

## Why k = 1 worked

At k = 1 the bound "node sum ≤ 1" is the set of **unit** facts
"every bit above position 0 is false".

* **Top-down.** Units propagate through each gate. W87 derives them
  explicitly: (¬A_i), (¬B_i) and (¬c_i), then (¬A_0 ∨ ¬B_0).
* **Bottom-up.** U(a, N) = (¬x_a ∨ S_N[0]) says "x_a makes the node sum
  nonzero". It is a single clause because nonzero means bit 0 once the
  higher bits are known false.
* **Together** they make the hole UP-exclusive. One true leaf falsifies
  every sibling subtree's bit 0, and through U, every leaf in it.

## What breaks at k ≥ 2

1. **The top-down facts are no longer units.**
   * "value(S_N) ≤ k" with k ≥ 2 is a set of clauses over N's bits
     forbidding each value from k + 1 to 2^w − 1. For example, at k = 2
     the high bits are false and (¬S_1 ∨ ¬S_0) holds.
   * The children's bounds "value(A) ≤ k", "value(B) ≤ k" and
     "value(A) + value(B) ≤ k" are clause sets over both children's low
     bits: about (k + 1)² forbidden pairs. Unit propagation alone does
     not push them through xor3 / majority gates; each needs a case split
     on the low bits.
2. **Bottom-up counting is no longer one clause.**
   * "t true leaves in N imply value(S_N) ≥ t" needs, for t ≥ 2,
     disjunctions over several bit patterns, such as
     (S_1) ∨ (S_0 ∧ …). That is several clauses, and one family per
     leaf set T.
   * Indexed by leaf sets, the lemmas number O(m^(k+1)).
3. **UP-k-exclusivity does not follow.** With k true leaves, the gates
   in subtrees whose leaves are still unknown stay unknown, so unit
   propagation never forces those leaves false. W78's generic finish
   then has no premise.

## What a working scheme would need

* **Per node, lemmas indexed by the node's value**, not by leaf sets: for
  each v ≤ k, clauses stating "value(S_N) = v implies the children's values
  sum to v". Then the counter refutation must be organised by node values,
  as W63 organised the commander by register levels, not by leaf
  positions.
* **Alternatively,** replace the verifier's sequential counter by the
  `tree` counter (`"counter": "tree"`, a verifier-built totalizer). Its
  tree shape could be aligned with the adder's tree, so that node-wise
  value lemmas compare like with like.

## Status

**Partial.** The obstacle is identified, and two designs are proposed;
neither is implemented. The tree-counter alignment looks like the shorter
path, because the verifier already builds a totalizer over the hole
literals in the given order.
