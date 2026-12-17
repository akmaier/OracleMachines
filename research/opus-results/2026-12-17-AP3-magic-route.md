# AP3 — a magic-square route from blinded clauses: decodes AN11's encoding and returns checked models for orders 3–5 in ≤ 0.8 s

Task (todo.md AP3, SAT recovery): a magic-square route from blinded clauses. It should decode AN11's sum gadgets into
numeric value labels via the s(0, 0) transitions, then use the Siamese / doubly-even constructions, giving checked models
for orders 3–5.

**Verdict: confirmed.**

- **Orders 3, 4, 5:** from AN11's exact blinded sources, the route recovers cells, value numbers, lines, geometry and partial-sum states. It returns models checked on every clause in 0.007 / 0.088 / 0.77 s.
- **Order 2** (UNSAT, no square) is declined, since the route answers only SAT.

This closes the magic-square half that AO5 left open.

## Decoding (`experiments/claude_ap3_magic_route.py`)

It uses literal space only.

1. **Exactly-one groups.** 2N clauses of width N, N = n²; every group literal lies in two groups.
2. **Transitions.** A ternary clause with one negated group literal is a sum transition (¬s ∨ ¬x ∨ s′). From a state literal s, its outgoing transitions are the clauses containing ¬s.
3. **Line starts.** The start s(0, 0) of each line is a unit literal that reaches more than one state after n transitions.
   - AN11's forbidden-final-state units look identical when walked backwards, but they reach only s(0, 0).
   - This distinction was added after the first try counted 104 "lines" for order 3.
4. **Cells and values.** At each depth all transitions share one group: the line's cell at that depth. The x literals' other groups are the values.
5. **Value numbers.** On one line, the depth-2 states are shared exactly by the value pairs with equal sums.
   - The value V whose pair (V, V) forms a sum class alone is 1 (or N; mirror images both give magic squares; for odd n the pair (N, N) exceeds M and has no state).
   - Every value W is numbered by the size of the sum class of (1, W), since sum 1 + W has W ordered pairs.
6. **Geometry.**
   - Two families of n pairwise disjoint lines are the rows and the columns; the remaining two lines are the diagonals.
   - Columns are ordered by the first diagonal.
   - Rows are ordered so that the second diagonal is the anti-diagonal: pair each row with the row its anti-diagonal cell points to, placed symmetrically.
7. **Model.**
   - **Values:** the Siamese (odd n) or doubly-even (n ≡ 0 mod 4) square is placed on the recovered grid.
   - **States:** every state literal, in its encoding polarity found by forward traversal, is false except those reached by the actual values along each line.
   - A first version defaulted the state variables to false in blinded polarity; fixed before the run.
   - The model is checked on every clause.

## Results

Results are in `experiments/results/ap3-magic-route/run.json`. Load average was about 24.

| order | AN11 source | truth | route | CPU |
|---|---|---|---|---|
| 2 | `0e9edfe4813d6ae8` | UNSAT | declined (no construction for order 2) | 0.001 s |
| 3 | `9a30d6d436708aa8` | SAT | **SAT, checked** | 0.007 s |
| 4 | `d304bd01c7ab5982` | SAT | **SAT, checked** | 0.088 s |
| 5 | `95892ec3c58098fe` | SAT | **SAT, checked** | 0.77 s |

## Conclusion

AP3 is **confirmed**. AN11's magic-square encoding can be decoded from blinded clauses alone: the sum-class sizes give the value numbers, and line disjointness gives the geometry. The classical constructions then give checked models, including the union's misses at orders 4 and 5, in under a second.

As a union route it would cover the family's SAT side. Orders ≡ 2 (mod 4) above 2 would need a third construction (LUX).
