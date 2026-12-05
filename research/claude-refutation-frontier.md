# Which leaf refutations would settle the 14 open UNSAT sources?

Written by the Claude assistant at the request of the main session, 2026-12-05.
Reproduce from the repository root (about 9 s):

```sh
python3 -m experiments.claude_refutation_frontier
```

Input: the 14 unresolved UNSAT `polarity` sources of
[`experiments/results/cnf-polarity-horn/report.json`](../experiments/results/cnf-polarity-horn/report.json)
(SHA-256 `12881ee6…dc325`, read only). Each archived selected plan is replayed
with the saved options and its root hash is checked.

## Method

Let "leaf $\ell$ is refuted" be a Boolean variable. Under three-valued
evaluation, root UNSAT is a monotone function of the set of refuted leaves.
Family leaves take their value; unrefuted unresolved leaves are UNKNOWN. An
`and` is UNSAT if any child is, an `or` is UNSAT iff both selected edges are,
and satisfiability-preserving rewrites pass the value through. The
inclusion-minimal refutation sets are computed bottom-up:

* a family leaf that is UNSAT gives $\{\emptyset\}$, and a SAT one gives no set;
* an unresolved leaf $\ell$ gives $\{\{\ell\}\}$;
* `and` gives the minimal members of the union of its children's sets;
* `or` gives the minimal members of $\{A\cup B\}$ over the two edges.

Every reported set is then checked by direct evaluation of the plan. Refuting
exactly that set makes the root UNSAT, and dropping any single member leaves
the root not UNSAT. The empty set does not settle any of the 14 roots.
Archived truth values are used only diagnostically. An independent DPLL
labels each unresolved leaf, so sets containing a satisfiable, and hence
irrefutable, leaf can be identified.

## Result

| case | group | unresolved leaves in plan | minimal sets (sizes) | leaf shape (vars / clauses, 3-CNF) |
|---|---|---:|---|---|
| 1058 | common_holdout3 | 1 | 1 (size 1) | 42 / 148 |
| 1193 | reuse_holdout3 | 1 | 1 (1) | 42 / 157 |
| 1226 | selection_holdout3 | 1 | 1 (1) | 44 / 174 |
| 1227 | selection_holdout3 | 2 | 1 (**size 2**) | 44 / 171 and 46 / 183 |
| 1302 | core_holdout3 | 1 | 1 (1) | 46 / 187 |
| 1336 | fresh3 | 1 | 1 (1) | 45 / 175 |
| 1338 | fresh3 | 1 | 1 (1) | 36 / 116 |
| 1340 | fresh3 | 1 | 1 (1) | 45 / 180 |
| 1372 | order_holdout3 | 1 | 1 (1) | 45 / 176 |
| 1376 | order_holdout3 | 1 | 1 (1) | 46 / 184 |
| 1408 | activity_holdout3 | 1 | 1 (1) | 43 / 164 |
| 1412 | activity_holdout3 | 1 | 1 (1) | 41 / 152 |
| 1478 | implied_holdout3 | 1 | 1 (1) | 44 / 169 |
| 1480 | implied_holdout3 | 1 | 1 (1) | 43 / 156 |

* Each source has a **unique** minimal refutation set, consisting of every
  unresolved leaf in its plan. There is no choice: no smaller set settles
  any root.
* 13 sources need one leaf refuted. Case 1227 needs both of its leaves, the
  two edges of one split.
* All 15 distinct leaves are UNSAT by DPLL, so every minimal set is feasible.
* **No leaf appears in the minimal sets of two sources.** The selected plans
  have no identical unresolved leaf whose refutation can be reused across roots.
* Work: 255 node visits and 41 set products at `or` nodes, with no set
  explosion.

## Interpretation

Each selected plan reduces its source to one, or for 1227 two, unresolved 3-CNF formulas
with 36–46 variables and 116–187 clauses. That is 3.2–4.1 clauses per
variable. Refuting all 14 roots through these plans requires all 15 distinct
leaves. Whether different leaves share smaller conflicting clause sets or
intermediate proof steps remains open. On each leaf a constant assignment
falsifies at least 21 clauses, excluding overlap caps through 20.
[Independent replay and measured overlap bounds](refutation-tree-splits.md)
