# W89: adder at-most-k certificates via the verifier's tree counter

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W89.

* **Code:** [`experiments/claude_w89_adder_tree_counter.py`](../../experiments/claude_w89_adder_tree_counter.py)
* **Command:** `python3 -m experiments.claude_w89_adder_tree_counter`
* **Output:** [`run.json`](../../experiments/results/w89-adder-tree-counter/run.json)

This closes the k ≥ 2 case that W88 left open.

## Idea

W88 showed that with the verifier's **sequential** counter, k ≥ 2 forces
lemmas indexed by leaf sets.

The verifier also offers `"counter": "tree"`, a totalizer over the hole
literals with a balanced split in the given order.

* **It splits exactly like V72's adder tree:** first half, then second
  half, recursively. With the hole literals in leaf order, the two trees
  align node by node.
* **A register r_N[v],** for v = 1 … min(size, k + 1), means "at least v
  of N's leaves are true". Registers have only upward clauses:
  (¬r_N[v] ∨ a[i+1] ∨ b[j+1]) for i + j + 1 = v.

## Lemmas

Lemmas are built bottom-up over the adder's internal nodes N. For each
v ≤ min(size, k + 1) and each value u < v:

  L(N, v, u) = (¬r_N[v] ∨ "S_N ≠ u")

That is, r_N[v] together with every bit of S_N equal to u's binary pattern
is impossible.

* **How each lemma is derived.** V89's CDCL runs on N's gadget, which
  contains:
  * N's gate clauses and the clauses that mention N's outputs;
  * N's totalizer clauses;
  * the children's L lemmas.

  The RUP lines, extended by the lemma's literals, are emitted before the
  lemma, as in W46 / W86. Leaves need no lemmas: a leaf's register and
  value are the literal itself.
* **End.** At the root:
  * the counter's unit r_root[k + 1] and the lemmas exclude every value
    ≤ k;
  * the comparator excludes every value > k;
  * a last gadget derivation over the root bits gives the empty clause.
* **Size.** Each node has at most (k + 1)² lemmas, each from a gadget whose
  size depends only on k and log m. Over O(m) nodes the total is
  polynomial.

## Results

The standalone verifier checks every certificate. The rebuilt encoding
equals V72's `wphp(k, n, False, 'adder')` clause for clause; this is
asserted for every instance.

| k | n | m | clauses | proof lines | verify CPU |
|---|---|---|---|---|---|
| 1 | 8 | 9 | 1,105 | 66 | 0.008 s |
| 1 | 64 | 65 | 82,945 | 653 | 0.70 s |
| 2 | 8 | 17 | 2,409 | 257 | 0.025 s |
| 2 | 64 | 129 | 168,641 | 2,419 | 1.6 s |
| 3 | 8 | 25 | 3,921 | 688 | 0.048 s |
| 3 | 64 | 193 | 279,745 | 6,584 | 2.7 s |

`run.json` has n = 16 and 32 as well.

* **All 12 certificates verify** (k = 1–3, n = 8–64).
* **Lines per hole literal are nearly constant in m:**
  * about 7–10 for k = 1;
  * about 15–19 for k = 2;
  * about 28–34 for k = 3.

  This is linear in m for fixed k.
* **At k = 1** the tree-counter proof is shorter than W87's sequential
  one: 653 against 777 lines at n = 64.

## Scope

* **Solver calls remain,** on gadgets of size depending on k and log m.
  An explicit gate-level derivation, as W87 did for k = 1, is not written.
* **The capacity route and CDCL were not run** on k = 2, 3 here. W69 /
  W81 cover V72's adder at k = 2, 3 for the route.
* **The general point:** choosing the verifier counter whose structure
  matches the encoding turns leaf-set lemmas into node lemmas.
