# F2 — FPT minimum repair for single-edge types

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after D4.

* **Base revision:** `de7e55b5`.
* **Command (about 4 CPU min):** `python3 -m experiments.claude_f2_edge_bipartization`
* **Code:** [`experiments/claude_f2_edge_bipartization.py`](../../experiments/claude_f2_edge_bipartization.py).
  Iterative compression is implemented here directly. Max-flow comes from
  networkx.
* **Output:** [`experiments/results/claude-f2-edge-bipartization/run.jsonl`](../../experiments/results/claude-f2-edge-bipartization/run.jsonl).

## Algorithm

**Input class.** Every non-anchor type contributes exactly one parity edge to
the router's labelled system (`_edges_skip`), and anchor edges are
undeletable. Minimum type deletion is then signed-graph balancing, also called
edge bipartization.

**Iterative compression:**

* Edges are added one at a time, keeping a solution S with |S| = k.
* When the new edge unbalances G − S, the algorithm compresses
  S′ = S ∪ {e}.
  * It tries every flip pattern of the at most 2(k+1) endpoints of S′, with
    one endpoint fixed by symmetry.
  * Undeletable S′ edges must stay satisfied.
  * For each pattern it takes a minimum s–t cut in G − S′, with unit
    capacity and infinite capacity on anchor edges.
* If no pattern gives a cut plus unsatisfied S′ edges of at most k, the
  optimum has grown by one, and S′ is kept.

**Exactness.** Every optimal assignment induces some flip pattern, and its
deleted set contains that pattern's cut.

**Work bound.** The number of max-flow calls is at most
(compressions) · 2^(2k+1). This does not depend on path or walk length.

**Checks on every input.**

* The returned set balances the system (`C._solve`).
* Every set-aside misses both orientations, which is the router's condition.
* The size equals D4's walk search wherever that search was run.
* The size equals the brute-force minimum on inputs with at most 22 types.
* On THETA the set is exactly the m copies of t*.

## Results

THETA(L)^m runs over 4 relabellings each. "Walk nodes" are D4's
`minimum_set_aside`, run where affordable.

| m | L | types | **max-flow calls (max over 4)** | compressions | CPU max (s) | walk-search nodes (max) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3 / 9 / 33 / 65 | 5–129 | 4 / 7 / 7 / 7 | ≤ 2 | ≤ 0.04 | 5 / 10 / 34 / — |
| 2 | 3 / 9 / 33 / 65 | 10–258 | 35 / 63 / 63 / 63 | ≤ 4 | 0.74 at L = 65 | 18 / 91 / 1,123 / — |
| 3 | 3 / 9 / 33 / 65 | 15–387 | 169 / 395 / 395 / 395 | ≤ 6 | 6.6 at L = 65 | 58 / 820 / — / — |
| 4 | 3 / 9 / 33 / 65 | 20–516 | 711 / 1,763 / 1,763 / 1,267 | ≤ 8 | 33.6 at L = 65 | — |

* **The explored states depend on m only.** For each m, the max-flow count
  stops growing once L ≥ 9: at most 7, 63, 395 and 1,763 for m = 1, 2, 3, 4.
  The walk search on the same inputs grows with L, for example from 91 to
  1,123 nodes at m = 2.
* **CPU time still grows with L,** because each max-flow runs on a graph of
  size Θ(m·L). The growth is polynomial: about linear per flow in this
  networkx implementation. At m = 4, L ≥ 33 exceeds the 10 CPU s stopping
  budget (11–34 s), which was F2's stated stop. The exponential factor is in
  m only.
* **Random signed graphs** (16 inputs, 8 or 12 bits, a spanning tree plus 2
  or 4 extra edges): the optimum ranges from 0 to 2. It equals the walk
  search and brute force on 16/16, with at most 21 max-flow calls.
* **No disagreement anywhere.** Across all 80 inputs, compression's minimum
  equals every comparator that was run.

## Scope

* **Only single-edge types.** On A3's CNF families every type is pinned
  through the anchor bits. Each endpoint carries one fresh bit per incident
  disagreement edge, so it contributes several parity edges, and the input
  falls outside this class. Pairs and paired defects contract to single
  root–z edges. Stars and cycles do not.
  * The A3 comparison asked for in F2 therefore runs on contracted pair
    families only implicitly. It was **not run**, and this is stated rather
    than claimed.
  * Types that label several edges form the open labelled-deletion case.
* **What this establishes:** for the single-edge class, D4's L-dependence
  comes from walk-label branching, not from the problem itself.
