# AQ9 — a Costas route from blinded clauses: AO11's SAT misses n = 14, 15, 16 decided in ≤ 0.24 s with checked models (8 / 22 fired, 0 wrong)

Task (todo.md AQ9, SAT recovery): a Costas route from blinded clauses (recover AN4's permutation-matrix structure and
displacement gadgets, then Welch / Lempel–Golomb by order) decides AO11's SAT misses n = 14, 15, 16 with checked models.

**Verdict: confirmed.**

- **AO11's misses:** on AO11's blinded plain sources the route decides n = 14, 15 and 16 (SAT) in 0.10 / 0.14 / 0.24 s, each model checked on every clause.
- **AN4's plain members:** it also decides n = 6, 9, 10, 11 and 12.
- **Declines:** every prefix (UNSAT) member, because the constructed model violates the prefix units, which the check catches; and orders 7, 8, 13, which have no construction here.
- 8 of 22 sources fired, 0 wrong.

## Recognition (`experiments/claude_aq9_costas_route.py`)

It uses literal space only.

1. **Exactly-one groups.** The 2n clauses of width n.
   - The two families are separated by disjointness: groups of one family are pairwise disjoint, while a row and a column share exactly one literal.
   - The first version took each literal's first owner group as its row, which is wrong after blinding shuffles group order. Fixed before the panel.
2. **Displacement gadgets.**
   - Each z occurs in ternary clauses (¬x ∨ ¬x′ ∨ z) over two group literals. The z's split into at-most-one cliques, one per (dx, dy), and a clique's size is n − dx.
   - In the dx = 1 cliques, the joined groups of one family form a path: those are the rows, ordered along the path, up to reversal.
   - Each pair is then oriented by the row order. The clique whose oriented column pairs form one directed path covering all columns has dy = ±1, and it orders the columns.
3. **Model.**
   - A Costas permutation of order n is placed at x(row i, column π(i)). It comes from Welch W1 (p − 1), Welch minus corner (p − 2), or Lempel–Golomb over GF(16) for 14 (AP11).
   - Each z is set to whether its own (i, dx, dy) is realized.
   - The model is checked on every clause. If it fails, as on prefix sources, the route declines.

Reversing rows or columns preserves the Costas property, so the unresolved direction does not matter.

## Results

Results are in `experiments/results/aq9-costas-route/run.json`. Load average was about 25–26.

| family | n | plain (SAT) | prefix (UNSAT) |
|---|---|---|---|
| AN4 | 6 | **SAT** 0.003 s | declined (prefix units) |
| AN4 | 7, 8 | declined (no construction) | declined |
| AN4 | 9, 10, 11, 12 | **SAT** ≤ 0.065 s | declined (prefix units) |
| AO11 | 13 | declined (no construction) | declined |
| AO11 | **14, 15, 16** | **SAT** 0.097 / 0.14 / 0.24 s | declined (prefix units) |

## Conclusion

AQ9 is **confirmed**. The Costas structure, including row and column order, is recoverable from blinded clauses through the displacement gadgets' clique sizes and their dx = 1 paths. With Welch and Lempel–Golomb constructions, the route decides AO11's three SAT misses with checked models in under 0.25 s, and fires only where its construction fits.

Orders 7, 8 and 13 would need further constructions, such as Golomb with corner removals or the Taylor variants.
