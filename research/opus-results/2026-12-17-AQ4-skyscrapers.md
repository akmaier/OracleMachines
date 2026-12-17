# AQ4 — untouched family, Skyscraper puzzles: the frozen union decides all 12 sources (n = 4–6), 0 wrong, no miss

Task (todo.md AQ4, untouched family): Skyscraper puzzles (Latin squares with visibility clues), seeded with a solution
(SAT) and with one clue changed to make them unsolvable (UNSAT; truth by exhaustive search), through the frozen union up
to a first miss.

**Verdict: no miss on the frozen range.**

- The union v7k23 decides all 12 blinded sources (n = 4, 5, 6; k = 0, 1; SAT and UNSAT). Each certificate or model replays ok under v11; 0 wrong.
- **Deviation, recorded before the freeze:** n = 7 was dropped from the generator because its exhaustive truth search did not finish within 30 minutes. So the range is n = 4–6, not 4–7, and no first miss is reached.

## Protocol (`experiments/claude_aq4_skyscrapers.py`, frozen in `625bc3e0c` before evaluation)

**Instances**, seeded `aq4:<n>:<k>`:

- a random Latin square (seeded backtracking), with all 4n clues from it, gives the SAT member;
- the UNSAT member changes the first clue (in seeded order) to a value for which an exhaustive search finds no Latin square meeting all clues.

**Encoding:**

- a one-hot cell for each height, with a Latin row / column exactly-one;
- per clue, the prefix maximum m(j, h) and visibility vis(j) ↔ ∃h (height h ∧ ¬m(j − 1, h));
- exactly clue-many vis by a sequential counter.

**Blinding and protocol:**

- blinding as AC17 with seed `aq4:blind:<canonical hash>`;
- AG6's uniqueness check passes;
- the manifest was committed before the run;
- one 10 s clock per source, with v11 replay.

## Results

Results are in `experiments/results/aq4-skyscrapers/` (`eval.json`, `eval.jsonl`). Load average was about 22–23.

| n | clauses | true clues (SAT) | changed clue (UNSAT) |
|---|---|---|---|
| 4 | 3,296 | cdcl_first, 0.60 / 1.13 s | cdcl_first, 0.66 / 0.71 s |
| 5 | 6,945 | cdcl, 6.82 / 6.81 s | w8, 2.51 / 2.69 s |
| 6 | 12,840 | cdcl, 7.26 / 7.02 s | cdcl, 7.20 / 7.10 s |

**The margin shrinks quickly.** From n = 5 on, the SAT members are decided only by the final CDCL, at 6.8–7.3 s of the 10 s clock, so n = 7 would likely miss. The generator's truth search, not the union, limited the range.

## Conclusion

AQ4 reaches no first miss on n = 4–6: 12 / 12 decided, 0 wrong. The family stays within the union's reach so far only through its CDCL fallback, which already uses about 70% of the clock at n = 6.

AR11 (the per-route CPU on the misses) has nothing to diagnose on this panel.
