# W90: the tree-counter scheme on other encodings (partial: totalizer done)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W90.

* **Code:** [`experiments/claude_w90_totalizer_tree_counter.py`](../../experiments/claude_w90_totalizer_tree_counter.py)
* **Command:** `python3 -m experiments.claude_w90_totalizer_tree_counter`
* **Output:** [`run.json`](../../experiments/results/w90-totalizer-tree-counter/run.json)

## Totalizer at-most-k

**The trees align.** V62's totalizer splits exactly like the verifier's
tree counter: xs[:len//2], then xs[len//2:].

* **The encoding's registers r_N[v]** are defined upward: (a_i ∧ b_j →
  r_N[i + j]). The root carries the unit (¬r_root[k + 1]).
* **The verifier's registers R_N[v]** go the other way:
  (¬R_N[v] ∨ A[i+1] ∨ B[j+1]).

**Lemmas, bottom-up:** M(N, v) = (¬R_N[v] ∨ r_N[v]). The verifier's
register implies the encoding's.

* Each is derived by V89's CDCL on N's gadget, as in W89. The gadget holds
  N's encoding clauses (those with a positive r_N literal), N's verifier
  clauses and the children's M lemmas.
* Leaves need no lemma: there both registers are the literal itself.
* **Finish:** R_root[k + 1], M(root, k + 1) and (¬r_root[k + 1]) give the
  empty clause.

### Results

The standalone verifier checks every certificate. The rebuilt encoding
equals V62's `wphp(k, n, False, 'totalizer')` clause for clause; this is
asserted.

| k | n | m | **W90 lines** | W43 lines (explicit, sequential counter) | W78 lines (generic) | verify CPU |
|---|---|---|---|---|---|---|
| 2 | 8 | 17 | **41** | 98 | 122 | 0.005 s |
| 2 | 64 | 129 | **321** | 798 | 8,130 | 0.29 s |
| 3 | 8 | 25 | **72** | 184 | 2,049 | 0.01 s |
| 3 | 64 | 193 | **576** | 1,500 | — | 0.69 s |

`run.json` has n = 16 and 32 as well.

* **All 8 certificates verify.**
* **Lines per hole literal:** 2.5 for k = 2 and 3.0 for k = 3, constant
  in m.
* **About 2.5 times shorter than W43's explicit proof** with the
  sequential counter, and orders of magnitude shorter than W78's generic
  proof.
* **Matching the counter to the encoding's own tree pays off** again, as
  in W89.

## Sorting and selection networks: not attempted

W72's networks are not trees. Batcher's odd-even merge sort shares wires
between merge stages, so there is no node-by-node alignment with the
verifier's totalizer. Two possible designs, neither run:

* **Interface lemmas** over wire bundles at merge-stage boundaries.
* **A verifier counter built on the network's own comparators.** The
  current verifier has no such counter.

**Status: Partial.** The totalizer is done; the networks are open.
