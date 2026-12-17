# AQ3 — AP4's 15 × 15 solvable nonograms by line solving: solved from the clues in ≤ 0.05 s (0–1 branches), models checked on the blinded sources

Task (todo.md AQ3, SAT recovery): AP4's 15 × 15 solvable nonograms solved by line solving (per line, intersect the
placements consistent with the known cells; iterate to fixpoint; branch on a cell when stuck), models checked on the
blinded sources within 10 s.

**Verdict: confirmed.**

| Puzzle | Line solving | Branches |
|---|---|---|
| 15 × 15, k = 0 | 13 rounds, 0.039 s | 1 |
| 15 × 15, k = 1 | 10 rounds, 0.048 s | none |

- Both puzzles are solved from the clues alone, without the generating grid. The solved grids happen to equal the generating ones.
- Written as full models of AP4's encoding, both satisfy every canonical clause and every clause of AP4's exact blinded sources (sha256 = manifest).
- End to end, including regenerating the ~300k-clause blinded source for the check, each takes about 2.9 s, against the union's 10 s timeouts.

## Method (`experiments/claude_aq3_nonogram_lines.py`)

**Line solving:**

1. For each line, keep the placements (`AP4.placements`) consistent with the known cells.
2. Fix every cell on which all remaining placements agree.
3. Repeat over all rows and columns until nothing changes.
4. If unknown cells remain, branch on the first one (black first) and recurse.

**Model:**

- the cells;
- per line, the placement equal to the solved line set true and all others false, with variables allocated as `AP4.encode` allocates them;
- checked on every canonical clause, then mapped through `AC17.blind` (AP4's seed) and checked on the blinded source.

## Results

Results are in `experiments/results/aq3-nonogram-lines/run.json`. Load average was about 26.

| k | AP4 source | rounds | branches | solve | canonical / blinded | total |
|---|---|---|---|---|---|---|
| 0 | `00ee162b0ea2544e` | 13 | 1 | 0.039 s | ok / ok | 2.9 s |
| 1 | `de45a0ccd71f4f2b` | 10 | 0 | 0.048 s | ok / ok | 2.9 s |

## Conclusion

AQ3 is **confirmed**. Line solving recovers both 15 × 15 solvable nonograms almost without search (0–1 branches) in under 0.05 s, with models checked on the blinded sources.

Together with AQ2's 1-line refutations, all four of AP4's 15 × 15 misses are now decided with checks. The union's timeouts there come from the size of the placement encoding.
