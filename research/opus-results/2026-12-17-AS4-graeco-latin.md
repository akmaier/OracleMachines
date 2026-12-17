# AS4 — untouched family, Graeco-Latin squares: the frozen union decides 11 / 14 (0 wrong); first misses at order 7 (SAT) and order 6 (UNSAT, Tarry)

Task (todo.md AS4, untouched family): pairs of orthogonal Latin squares of order n with a few seeded givens, n = 3–7.

- **SAT members:** givens taken from a constructed pair.
- **UNSAT members:** orders 2 and 6, where no pair exists; and contradictory givens at n = 4, 5, with the truth from an exhaustive search.

All run through the frozen union up to a first miss.

**Verdict: first misses found.** v7k23 decides 11 of the 14 blinded sources, 0 wrong, with every replay ok.

| First miss | Sources | Clauses | Result |
|---|---|---|---|
| SAT | both order-7 members | 64,106 | timeout |
| UNSAT | order 6 with no givens | 26,136 | timeout |

Order 6 is Euler's 36-officers problem, whose impossibility (Tarry 1900) is a classic hard case for resolution-based solvers.

## Protocol (`experiments/claude_as4_graeco_latin.py`, frozen in `9d9d8278a` before evaluation)

**SAT members, n = 3, 4, 5, 7 (k = 0, 1).**

- A pair is constructed as (r + c, 2r + c) mod n for odd n, or over GF(4) for n = 4.
- It is scrambled by seeded row, column and two symbol permutations.
- n seeded cells are given, with both values.

**UNSAT members.**

- Orders 2 and 6 with no givens.
- At n = 4, 5, k = 0, 1: one given's A value is changed. The first change in seeded order for which an exhaustive search finds no completion is used.

**Exhaustive search.** Cells are filled row-major, with pair, row and column checks, and at most 5M nodes.

**Changes made before the freeze.**

- The search's sound given-pruning was added after the plain search kept hitting the node cap at n = 5: givens that clash with each other give 0 at once, and a given's pair and its row / column values are reserved.
- Two fallbacks were added along the way (change A and B together; repeat another given's pair). With the pruning they are never used.

**Encoding:**

- a one-hot cell for each value, with a Latin exactly-one in each square;
- orthogonality as (¬a(p, v) ∨ ¬b(p, w) ∨ ¬a(q, v) ∨ ¬b(q, w)) for every pair of cells and every pair of values;
- givens as unit clauses.

**Blinding and protocol:**

- blinding as AC17 with seed `as4:blind:<canonical hash>`;
- AG6's uniqueness check;
- the manifest was committed before the run;
- one 10 s clock per source, with v11 replay.

## Results

Results are in `experiments/results/as4-graeco-latin/` (`eval.json`, `eval.jsonl`). Load average was about 24.

| n | clauses | SAT (givens) | UNSAT |
|---|---|---|---|
| 2 | 72 | — | no pair: cdcl_first, 0.59 s |
| 3 | 546 | probSAT, 2.25 / 2.53 s | — |
| 4 | 2,600 | probSAT, 0.68 / 0.73 s | changed given: w8, 1.17 / 1.23 s |
| 5 | 9,160 | cdcl, 6.94 / 6.92 s | changed given: v67, 3.93 / 4.09 s |
| 6 | 26,136 | — | **no pair: timeout** |
| 7 | 64,106 | **timeout × 2** | — |

## Conclusion

AS4 finds the union's reach on Graeco-Latin squares:

- SAT up to order 5, with order 5 needing the final CDCL at 6.9 s;
- the small contradictions and Euler's order 2.

It misses order 7 (SAT) and Tarry's order 6 (UNSAT). An order-6 refutation would need a structural argument well beyond the current certificate kinds. Order 7 SAT is within reach of a construction route like AQ9's, since (r + c, 2r + c) works for every odd n, once a decoding of the two squares is available.
