# AR8 — a nonogram route from blinded clauses: AP4's placement encoding decoded without geometry; all 6 SAT members decided (15 × 15 in ≤ 2.2 s), 0 wrong

Task (todo.md AR8, SAT recovery): decode AP4's placement encoding from blinded clauses (cell variables, per-line
placement groups and their cell implications), run AQ3's line solver on the decoded lines, and decide AP4's 15 × 15 SAT
members within 10 s with models checked on the blinded sources.

**Verdict: confirmed.**

- **SAT members.** On AP4's 12 blinded sources the route decides all 6 solvable members (5 × 5, 10 × 10, 15 × 15) with models checked on every clause. The 15 × 15 ones take 2.14 and 1.89 s, with 0–1 branches.
- **UNSAT members.** It declines all 6 count-mismatch members, because line solving finds no solution. The route answers SAT only, so a complete search without a solution is reported as a decline, not as UNSAT.
- 0 wrong.

## Decoding (`experiments/claude_ar8_nonogram_route.py`)

The decoding uses literal space only and never recovers rows, columns or clues.

1. **Placement literals.** These are literals x such that every clause containing ¬x is binary: a placement occurs negated only in at-most-one and channelling binaries.
2. **Lines.** A line is a clause made only of placement literals that are pairwise at-most-one, and whose members fix, through their binaries {¬p, ℓ} with var(ℓ) outside the clause, one common variable set (the line's cells) with pairwise distinct assignments.
   - Only lines whose cell set has the most common size (the board width) are kept. No variable may lie in two lines.
3. **Solving.** Line solving runs on these tables, as AQ3 does but with no clues:
   1. per line, keep the placements consistent with the known cells;
   2. fix the cells on which all of them agree;
   3. repeat until nothing changes;
   4. branch on the first open cell, true first.
4. **Model.** The cells' values; per line, the matching placement true and the others false; then every clause is checked.

**Two false lines found on the 5 × 5 boards, both fixed before this result.**

| Candidate | Why it passed the earlier tests | What rules it out |
|---|---|---|
| A cell clause (¬cell ∨ blacks) | It can pass the at-most-one test when a cell literal also passes test 1 | Its members do not fix one common cell set |
| The unit clause of a forced cell | It passes trivially | It fixes a cell set of another size (2 or 6 instead of 5) |

A first fixpoint filter that removed literals without channels was replaced, because it was greedy and could drop a true line.

## Results

Results are in `experiments/results/ar8-nonogram-route/run.json`. Load average was about 23.

| n | k | solvable (SAT) | count-mismatch (UNSAT) |
|---|---|---|---|
| 5 | 0 / 1 | **SAT**, 0.002 s (1 / 0 branches) | declined, no solution |
| 10 | 0 / 1 | **SAT**, 0.09 / 0.06 s (2 / 4 branches) | declined, no solution |
| 15 | 0 / 1 | **SAT**, 2.14 / 1.89 s (1 / 0 branches; 318k / 303k clauses) | declined, no solution |

| | Count |
|---|---|
| Sources | 12 |
| Fired | 6 |
| Wrong | 0 |
| SAT members missed | none |

## Conclusion

AR8 is **confirmed**. AP4's nonogram encoding is decodable from blinded clauses as a set of table constraints: placement groups and the cells they fix. Line solving on those tables decides every solvable member, including the 15 × 15 union misses, in about 2 s with checked models. Most of that time is spent reading the 300k-clause encoding.

On the UNSAT side the same search refutes every count-mismatch member, but without a certificate. AQ2's 1-line RUP refutations cover those.
