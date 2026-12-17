# AP4 — nonograms (untouched family): the union decides all 5 × 5 and 10 × 10 sources; first misses at 15 × 15 (both truths)

Task (todo.md AP4): nonograms, a family no file mentions. Seeded 5 × 5 to 15 × 15 puzzles with a solution (SAT), and the
same puzzles with one clue changed to make them unsolvable (UNSAT), through the frozen union up to a first miss. Protocol
frozen first.

**Result:** v7k23 decides 8 of 12 blinded sources, all replayed by v11, none wrong.

- **All of 5 × 5 and 10 × 10**, both kinds, in at most 5.1 s.
- **First misses at 15 × 15** for both the SAT and the UNSAT members. All four time out, at about 300,000 clauses each.

**Change from the row's wording:** the UNSAT members use a row / column **count mismatch** rather than "truth by exhaustive line solving", so truth follows from counting:

- the first run of one row clue is lengthened by one cell where the row still fits;
- the row clues then demand one more black cell than the column clues allow.

## Protocol (frozen at `96a519734`, before the union run)

All code is in `experiments/claude_ap4_nonogram.py`.

**Encoding.**

- cell variables;
- per line, one variable per valid placement of its runs, with exactly one placement chosen;
- each cell equivalent to the OR of the chosen placements covering it, in both directions.

**Instances** (seed `ap4:<n>:<k>`): a random grid of density 0.5. The SAT member is its own clues, so a solution exists by construction. The UNSAT member is the count mismatch above. n = 5, 10, 15 with k = 0, 1: 12 sources with 371–318,262 clauses.

**Blinding:** as AC17, with seed `ap4:blind:`. AG6's uniqueness check passed. The manifest (`82c503e7…`) was committed first.

**Arm:** v7k23 with one 10 s CPU clock and v11 replay. Load average was about 23–24.

## Results

Results are in `experiments/results/ap4-nonogram/eval.json` (`71c1e0e8…`) and `eval.jsonl`.

| n | k | kind | truth | clauses | v7k23 | route | CPU |
|---|---|---|---|---|---|---|---|
| 5 | 0 | solvable | SAT | 380 | certified | probsat | 0.62 s |
| 5 | 0 | count mismatch | UNSAT | 371 | certified | cdcl_first | 0.58 s |
| 5 | 1 | solvable | SAT | 386 | certified | cdcl_first | 0.55 s |
| 5 | 1 | count mismatch | UNSAT | 373 | certified | cdcl_first | 0.57 s |
| 10 | 0 | solvable | SAT | 16,908 | certified | v67 | 5.11 s |
| 10 | 0 | count mismatch | UNSAT | 16,838 | certified | w8 | 1.34 s |
| 10 | 1 | solvable | SAT | 11,415 | certified | cdcl_first | 0.70 s |
| 10 | 1 | count mismatch | UNSAT | 11,379 | certified | cdcl_first | 0.77 s |
| **15** | 0 | **solvable** | **SAT** | 318,262 | **timeout** | — | 10.0 s |
| **15** | 0 | **count mismatch** | **UNSAT** | 302,932 | **timeout** | — | 10.0 s |
| 15 | 1 | solvable | SAT | 303,369 | timeout | — | 10.0 s |
| 15 | 1 | count mismatch | UNSAT | 299,175 | timeout | — | 10.0 s |

## Notes

- **The count-mismatch members up to 10 × 10 are refuted quickly.** Line-local propagation (a run that cannot fit next to its column constraints) finds the conflict without global counting, which the PHP-like counting argument would otherwise need.
- **The 15 × 15 encodings are large** (about 300,000 clauses from the placement enumeration), and the union does not finish them in 10 s. A line-solving route (propagate each line's placements to fixpoint, then branch) is the natural structure here.

## Conclusion

On nonograms the union decides every 5 × 5 and 10 × 10 member, solvable and count-mismatched, and first misses both truths at 15 × 15, where the placement encoding exceeds 300k clauses.
