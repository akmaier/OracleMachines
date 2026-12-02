# One barrier can certify several mandatory pairs

The eight open shuffled formulas with incompatible columns or signed exclusions now have checked UNSAT decisions. The new stage ran only after a tentative row matching failed to lift to a source model. At most 1,986,875 operations and 189,560 words were needed on those eight formulas, within the two-million-operation and 200,000-word caps. The other 396 archived queries retained the same verdict, work and peak storage. All 168 separate triangle-free controls retained their results and costs. [Query ledger](../experiments/results/cnf-mandatory-pairs/build.json).

## When an edge is mandatory

With triangle-free permissions in each physical column, every source placement yields a row matching of size at least the required saving $s=h-w$. If the union graph has a matching of size $s+1$, deleting any single edge still leaves $s$ disjoint pairs. Otherwise find an odd-component barrier $B$ for the union graph. Deleting a candidate edge certifies it mandatory if the checked upper bound on the resulting graph falls below $s$. Because a size-$s$ matching has already been found, every mandatory edge lies in that matching.

For a fixed $B$, count the odd connected components of $G-B$. Deleting an edge can raise this count only by splitting an even component into two odd pieces. One depth-first traversal identifies all bridges, computes subtree parity and records just those splits. Recompute the numerical bound with two extra odd components before accepting the edges. This detects exactly the deletions certified by that barrier. Other barriers could certify additional edges. [Implementation](../experiments/cnf_mandatory_pairs.py).

The certified pairs need distinct physical columns. A bipartite matching failure proves a shortage. Mandatory pairs with one or two eligible columns also give a necessary 2-SAT projection including their mutual exclusions. A contradiction proves UNSAT. For a satisfying projected assignment, fix the corresponding columns, retain all other selected row pairs, place the remaining rows and check every signed exclusion before returning SAT. A failed lift can leave a satisfiable source open. [Projection and lift](../experiments/cnf_sharing_rank.py).

## Measurements

On 36 fresh shuffled formulas, the preceding policy decided ten and the new policy decides 30. Eight additional SAT cases lift a binary model and twelve additional UNSAT cases close by mandatory-pair conflicts. The six remaining open inputs are satisfiable. Each has a larger row matching, and the particular choice of pairs initially tried collides on a column. Independent generator placements verify those open cases.

On all 28 queries that reached the barrier deletion test, the shared traversal and a separate full recount per selected edge identified exactly the same mandatory pairs and verdicts. Total deletion-test work fell from 12,094 to 11,096 operations. End-to-end work fell from 55,185,439 to 55,184,441 operations. Source recognition and verification dominate the cost on this panel. Testing necessity adds coverage even when this particular reuse saves little total work.

Replay rebuilds all raw sources and checks the signed partitions and verdicts of decided cases. It independently packs permitted row subsets for the eight targets and all 36 fresh cases, and enumerates every placement on nine small controls. Regression tests compare the shared traversal with individual deletions on every four-vertex graph and barrier, and verify necessity against all size-one and size-two matchings on every five-vertex graph. [Replay](../experiments/results/cnf-mandatory-pairs/replay.json) · [Regression tests](../solver/test_cnf_mandatory_pairs.py).

Run `python3 -m experiments.measure_cnf_mandatory_pairs /tmp/mandatory-pair-run` with a fresh destination. The source and result hashes are bound by the [checkpoint](../experiments/results/cnf-mandatory-pairs/checkpoint.json). The separate all-size coloring construction and the classification of the 440 measured queries are documented in [Finite SAT schemes](finite-sat-schemes.md).
