# AT2 — a generalised Latin route for Graeco-Latin squares: orders 3–5 decided at once, but order 7 takes 34 s (k = 0) and over 300 s (k = 1), not 10 s

Task (todo.md AT2, SAT recovery): AS4's missed Graeco-Latin order-7 SAT members decided from blinded clauses within
10 s, with models checked on every clause.

**Verdict: refuted at 10 s.**

**What the route does decide.** It decodes every Graeco-Latin source except order 2: 6k² exactly-one groups, 3 per literal, plus the orthogonality 4-clauses as nogoods.

| Members | Result |
|---|---|
| SAT, orders 3, 4, 5 | Checked models in ≤ 0.09 s (2–8 nodes) |
| Changed-given UNSAT, n = 4, 5 | "No solution" at the root (0 nodes) |

**Where it fails.**

| Source | Time | Nodes |
|---|---|---|
| Order 7, k = 0 | 34.2 s | 1,582 |
| Order 7, k = 1 | over 300 s (no result) | |
| Tarry's order 6 | 10 s timeout | |

So the order-7 misses remain misses at the 10 s clock.

## Route (`experiments/claude_at2_graeco_route.py`)

**Decoding.**

- The groups are the width-k clauses whose literals are pairwise at-most-one; at k = 4 this excludes the orthogonality clauses. Every group literal must lie in the same number m ≥ 3 of them.
- Nogoods are all clauses of negated group literals.
- Givens are the positive units.

**Search.** AT8's exactly-one search with incremental arc consistency, generalised:

- a nogood with all members but one true falsifies the last;
- a nogood with all members but two true becomes a derived binary nogood for the branch. Once a cell's pair (v, w) is fixed, no other cell may take both v and w.

**Two versions failed before this result.**

| Version | What happened |
|---|---|
| Groups required to number m·k², with m groups per literal | Declined everything: each literal lies in 3 groups, not 6, and at k = 4 the 4-clauses have the same width as the groups. |
| Without derived binaries | Timed out at order 7 already for k = 0. |

## Results

Results are in `experiments/results/at2-graeco-route/` (`run.json` with a 10 s slice; `uncapped.json` for order 7 with a 300 s cap). Load average was about 25.

| n | SAT (givens) | UNSAT |
|---|---|---|
| 2 | — | declined (no group width ≥ 3) |
| 3 | SAT, 0.004 s | — |
| 4 | SAT, 0.02 s | changed given: no solution, 0.01 s |
| 5 | SAT, 0.07 / 0.09 s | changed given: no solution, 0.03 s |
| 6 | — | timeout (Tarry) |
| 7 | **timeout** at 10 s; uncapped: k = 0 SAT in 34.2 s (1,582 nodes), k = 1 over 300 s | — |

## Conclusion

AT2 is **refuted at the 10 s bound**. A clause-level exactly-one search with nogood propagation decides small Graeco-Latin squares, but order 7 with only 7 givens leaves too much freedom for search.

A construction route would be needed instead:

1. decode the two squares (which groups belong to A and to B);
2. align (r + c, 2r + c) with the givens by row, column and symbol permutations.
