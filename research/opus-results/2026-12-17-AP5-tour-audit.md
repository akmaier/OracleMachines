# AP5 — complement audit: the knight's-tour route never fires on the other exactly-one-heavy families (44 / 44 declined)

Task (todo.md AP5): AO5's tour route never fires on the other exactly-one-heavy families (AO4 Sudoku, AN4 / AO11 Costas,
AN11 magic squares, AK4 queens), whose clause shapes resemble a Hamiltonian-path encoding.

**Verdict: confirmed.** The route declines all 44 sources, with no firing and no wrong answer, at no more than 0.14 s each.

## Why each family is declined

| family | sources | decline reason | why |
|---|---|---|---|
| AO4 Sudoku | 10 | no exactly-one group family | Sudoku has four exactly-one families (cell, row, column, box), not exactly 2N groups of one width N |
| AK4 queens | 8 | no exactly-one group family | The at-least-one clauses are per vertex only (n² of width k), not a 2N / N family |
| AN4 Costas | 14 | no successor clauses | Rows and columns form the 2N / N family, but no clause has one negated group literal with all other literals in one common group |
| AO11 Costas | 8 | no successor clauses | as AN4 |
| AN11 magic squares | 4 | no successor clauses | The cell / value groups form a 2N / N family, but the sum gadgets' clauses involve state variables, not a successor structure |

## Protocol

The code is `experiments/claude_ap5_tour_audit.py`, frozen before the run. Each source is regenerated with its own module's frozen build and blinding, then `AO5.route` runs in a 10 s slice. Results are in `experiments/results/ap5-tour-audit/` (`run.json`, `run.jsonl`). Load average was about 22–23.

## Conclusion

AP5 is **confirmed**. The tour route's two structural tests, exactly one 2N / N exactly-one family and successor clauses whose tails share one group, separate the knight's-tour encoding from Sudoku, Costas, magic-square and queens encodings on all 44 sources. Each test fails for its own reason, and no decline takes more than 0.14 s.
