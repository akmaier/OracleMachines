# AQ1 — AP3's magic-square decoding is complete for every order n ≥ 3: proof, and decoding checked for n = 3–7

Task (todo.md AQ1, an all-size proof): AP3's decoding is complete for every order n ≥ 3. Sum-class sizes give the value
numbers, line disjointness gives the geometry, and the forward fan-out separates line starts from forbidden-final units.
Checked on AN11's encoding for n = 3–7.

**Verdict: confirmed.** The proof covers every n ≥ 3. Under fresh blindings, decoding succeeds for all n = 3–7.

| n | Outcome |
|---|---|
| 3, 4, 5, 7 | checked models |
| 6 | decoded; then declined, since AP3 had no construction for n ≡ 2 (mod 4) at the time (added in AQ8) |

## Proof

AN11's encoding of order n has N = n² cells and values, M = n(N + 1)/2, and per line a chain of partial-sum states s(k, t).

1. **Groups.** The cell and value exactly-one groups are the only 2N clauses of width N (any other width occurs a different number of times). Every group literal x(cell, value) lies in exactly one cell group and one value group.
2. **Transitions and starts.**
   - Transitions are the ternary clauses (¬s(k, t) ∨ ¬x ∨ s(k+1, t + v)), and from s(k, t) its outgoing transitions are exactly the clauses containing ¬s(k, t).
   - A line's start s(0, 0) is a positive unit. Following transitions n times from it reaches every reachable s(n, t): at least two states, since two different value sequences give different sums.
   - The other units are the forbidden final states ¬s(n, t). Walked backwards they reach only s(0, 0), because every backward path ends at the start. So "more than one state after n steps" identifies exactly the 2n + 2 starts.
3. **Cells and values.** From any state at depth k, all outgoing transitions use cell k of the line. Within each value group, cell k's group occurs in every transition while each value group occurs once, so the cell is the most frequent group. The other group of each x literal is its value.
4. **Value numbers.**
   - On any line, the depth-2 state reached by (V at cell 0, W at cell 1) is s(2, v + w). Two ordered pairs reach the same state iff their sums are equal.
   - The sum s has exactly s − 1 ordered pairs when s ≤ N + 1. The class of sum 2 is {(1, 1)} alone. For even n, sum 2N ≤ M also forms a class {(N, N)} alone; for odd n it exceeds M and has no state.
   - Taking an alone value as 1, the class of (1, W) has size (1 + W) − 1 = W. So the numbering is recovered exactly, or as its mirror image v ↦ N + 1 − v.
   - The mirror image of a magic square is magic, since every line sum becomes n(N + 1) − M = M.
5. **Geometry.**
   - Rows are n pairwise disjoint lines covering all cells, and so are the columns.
   - The two diagonals meet every row and every column. So the greedy family search finds exactly the rows and the columns (in either order; the transpose is magic too).
   - Ordering columns by the first diagonal and rows by the second makes the diagonals the main and anti-diagonal.

The recovered structure is therefore AN11's square up to the symmetries that preserve magic squares. Placing a magic square of order n gives a model, and the reached states complete it. A construction exists for every n ≥ 3: Siamese for odd n, doubly-even, and LUX for n ≡ 2 mod 4 (AQ8).

## Check (`experiments/claude_aq1_magic_decode.py`)

AN11's `magic(n)` with a fresh blinding (seed `aq1:blind:<n>`), then AP3's route. Results are in `experiments/results/aq1-magic-decode/run.json`. Load average was about 24.

| n | clauses | decoded | result | route CPU |
|---|---|---|---|---|
| 3 | 2,498 | yes | SAT, checked | 0.01 s |
| 4 | 16,982 | yes | SAT, checked | 0.10 s |
| 5 | 75,782 | yes | SAT, checked | 0.77 s |
| 6 | 263,132 | yes | declined: no construction (pre-LUX) | 3.7 s |
| 7 | 749,170 | yes | SAT, checked | 20.1 s |

## Conclusion

AQ1 is **confirmed**. AP3's decoding provably recovers AN11's magic-square structure for every order n ≥ 3, up to mirror and transpose, and it does so on fresh blindings for n = 3–7. With AQ8's LUX construction, every order n ≥ 3 is covered.
