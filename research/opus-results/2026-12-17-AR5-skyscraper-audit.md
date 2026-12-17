# AR5 — complement audit on AQ4's Skyscraper sources: no route fires (36 route runs), 0 wrong, every decline ≤ 0.004 s

Task (todo.md AR5): AO10's shape-gated routes plus AO5's tour, AP3's magic and AQ9's Costas routes on AQ4's Skyscraper
sources, a Latin-square family none of them targets. Prediction: no route fires, 0 wrong, every decline under 0.1 s.

**Verdict: confirmed.**

- **Shape.** AO9's shape test classifies all 12 sources as `other`, so no shape-gated route (linear, Mycielski, clique, tabucol, parity, graceful SAT) applies.
- **Remaining routes.** The tour, magic and Costas routes run on every source: 36 runs, all declined, the slowest in 0.004 s.
- **Why the magic and Costas routes decline at once.** Both look for an exactly-one family of 2k clauses of width k. The Skyscraper encoding has 3n² width-n clauses: cells, plus row and column per value.

## Protocol (`experiments/claude_ar5_skyscraper_audit.py`)

- **Sources:** AQ4's 12 blinded sources (n = 4–6, SAT and UNSAT), regenerated with AQ4's frozen build and blinding (`AM9.load`).
- **Routes:** every route is run, rather than stopping at the first decision as the portfolio does: the shape's routes as AO10 gates them, then tour, magic and Costas, each in its own 10 s slice (`AN8.slice_`).

Results are in `experiments/results/ar5-skyscraper-audit/run.json`. Load average was about 23.

| | value |
|---|---|
| sources | 12 (all shape `other`) |
| route runs | 36 (tour, magic, Costas × 12) |
| fired | 0 |
| wrong | 0 |
| slowest decline | 0.004 s |

## Conclusion

AR5 is **confirmed**. On a Latin-square family that none of the routes targets, no route fires and every decline costs milliseconds. The routes' recognition stays specific to their own families, consistent with AQ5's and AQ10's audits.
