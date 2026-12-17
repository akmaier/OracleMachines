# AR1 — AQ9's Costas recognition is complete for every order n ≥ 4 (proof); checked on fresh blindings n = 4–20, 17 / 17 correct

Task (todo.md AR1, all-size proof): AQ9's Costas recognition is complete for every order n ≥ 4 on AN4's encoding. The
group families separate by disjointness, the dx = 1 cliques (size n − 1) join the rows in one path, and exactly the
dy = ±1 cliques give one directed column path. Check on fresh blindings of plain sources n = 4–20.

**Verdict: confirmed.**

- **Proof.** Below.
- **Check.** On fresh blindings (seed `ar1:<n>`) of AN4's plain sources n = 4–20, `AQ9.recognize` recovers rows and columns in their true order, up to reversal, for all 17 orders (checked by mapping back through the blinding). Recognition takes at most 0.37 s, at n = 20 with 123,160 clauses.
- **Full route.** For the 12 orders with a construction (4, 5, 6, 9, 10, 11, 12, 14, 15, 16, 17, 18), the route's model checks on every clause.

## Proof

**AN4's encoding.**

- Variables x(i, v), for row i and column v.
- For each (dx, dy), with 1 ≤ dx ≤ n − 1 and 0 < |dy| ≤ n − 1, one z per row i < n − dx, defined by the ternaries (¬x(i, v) ∨ ¬x(i + dx, v + dy) ∨ z) over the columns v where v + dy is in range. Those columns are never empty, since |dy| < n.
- Pairwise at-most-one binaries over the z's of one (dx, dy).

Blinding renames variables and flips signs. The steps below use only clause widths and literal co-occurrence, which blinding preserves. Fix n ≥ 4.

1. **Groups.** Only the 2n at-least-one clauses have width ≥ 4; the others have width 1, 2 or 3. So the width-n clauses are exactly the groups. Each x literal lies in one row group and one column group.
   - Rows are pairwise disjoint, and every column meets every row in exactly one literal. So group 0 together with the groups disjoint from it is exactly group 0's family, and the rest is the other family.
2. **Gadgets.** A ternary with two negated group literals and one non-group literal is a gadget clause, and the non-group literal is its z.
   - The binaries between z's are exactly the at-most-one clauses within one (dx, dy), since z's of different displacements share no clause. So the connected components are the (dx, dy) classes, each a clique of size n − dx.
   - Size n − 1 holds iff dx = 1.
3. **Row order.**
   - **Row family.** In the dx = 1 cliques, every pair joins rows i and i + 1, for every i ≤ n − 2. So the row graph is exactly the path 0 – 1 – … – n − 1, which has two ends and degree at most 2.
   - **Column family.** Applying the same test to the column family joins columns v and v + dy for every dy ≠ 0 that fits, so column 0 is joined to every other column. With n ≥ 4 that is degree ≥ 3, so the test rejects it.
   - So the test picks the rows, and orders them along the path up to reversal.
4. **Column order.** In the clique (dx = 1, dy), orienting every pair from the lower row to the higher one gives the column map v ↦ v + dy, defined on n − |dy| columns.
   - It has n − 1 entries and a single start only for |dy| = 1. For dy = +1 it is the path 0 → 1 → … → n − 1; for dy = −1, the reverse.
   - So the first accepted clique orders the columns up to reversal.

A Costas array stays Costas under reversing rows or columns. So any construction of order n gives a model, and completeness of recognition reduces construction to "is there a Costas permutation of order n we can build". ∎

## Check (`experiments/claude_ar1_costas_recognition.py`)

Results are in `experiments/results/ar1-costas-recognition/run.json`. Load average was about 21–23.

| n | clauses | recognition | rows / columns correct | full route |
|---|---|---|---|---|
| 4–13 | see run.json | ≤ 0.07 s | ✓ | SAT for 4, 5, 6, 9, 10, 11, 12 |
| 14–18 | 37k–80k | 0.07–0.22 s | ✓ | SAT, 0.14–0.28 s |
| 19, 20 | 100k, 123k | 0.30, 0.37 s | ✓ | no construction (19 + 1 = 20 not prime; 19 + 2 = 21 not prime) |

17 of 17 orders are recognized with the correct row and column orders.

## Conclusion

AR1 is **confirmed**. AQ9's recognition provably recovers the row and column orders of AN4's Costas encoding at every order n ≥ 4, and does so on all 17 fresh blindings checked. The route's reach is therefore limited only by its constructions (AR2).
