# T19-08 — the Skyscraper encoding's Latin part decodes exactly once visibility definitions are filtered out; a group-branching DPLL over it decides n ≤ 5 (and 3 / 4 at n = 6), but times out from n = 6 on, where the union's CDCL still succeeds

Task (todo.md T19-08): can the Skyscraper encoding's Latin part be decoded once the visibility clauses are separated? S19-19 had found the encoding not 3k²-decodable. Report the decoding rule, its exactness on the AQ4 / AS8 / R19-08 sources, and route verdicts.

**Result: decoding yes, route only for small n.**

## Decoding rule (`experiments/claude_t19_08_skyscraper_route.py`)

1. **Candidates.** The clauses of one width k ≥ 3 whose literals are pairwise at-most-one, as in AT2's test.
2. **The failure.** Visibility definitions (¬v ∨ ge-literals of one cell) pass this test too. Their auxiliary literal occurs in a single candidate, and they also skew the true literals' counts.
3. **The filter.** Drop every candidate that contains a literal occurring in fewer than 3 candidates, and repeat.
4. **The result** must be 3k² groups with every literal in exactly 3: cells, row-heights and column-heights.

**Exactness:** with blinding seed `t:<n>` on AQ4's generator, n = 4, 6, 8, the decoded groups mapped back through the blinding equal the canonical Latin groups exactly. On all 24 panel sources (n = 4–9) the decoder returns 3n² groups.

## Route

The route is a DPLL that branches only on the decoded groups (fewest candidates first). It propagates over **all** clauses, visibility auxiliaries included, with verifier v16's watched-literal State and undo per branch. A model is checked on every clause; exhaustion means "no solution". It ran in a 10 s slice.

| n | SAT (true clues) | UNSAT (changed clue) |
|---|---|---|
| 4 | SAT ×2, 0.02–0.03 s (7 / 12 nodes), models accepted | no solution ×2, ≤ 0.03 s |
| 5 | SAT ×2, 0.09 / 0.18 s (85 / 219 nodes), accepted | no solution ×2, ≤ 0.09 s |
| 6 | k = 0 SAT 8.12 s (9,079 nodes), accepted; **k = 1 timeout** | k = 0 no solution 0.43 s; **k = 1 timeout** |
| 7, 8, 9 | **timeout ×6** | **timeout ×6** |

The 10 decided verdicts all agree with the truth. The five SAT models are accepted by verify_model (rc 0). The "no solution" verdicts carry no certificate.

## Conclusion

T19-08 is **answered on decoding**: the Latin part of the Skyscraper encoding is recoverable from blinded clauses by the iterated count filter. As a solver, though, branching on the Latin groups with plain propagation through the visibility auxiliaries scales worse than the union's CDCL. That CDCL decides n = 7–9 at 7.7–10 s (AS8, R19-08, S19-09), and the route times out there. The decoding is useful as structure, for example for a visibility-aware propagator, rather than as a stand-alone search.
