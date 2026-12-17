# AP10 — complement audit: the full portfolio fires on none of the 22 Sudoku, magic-square and Costas sources (0 wrong, union decisions unchanged)

Task (todo.md AP10): AO10's full portfolio on the new families (AO4 Sudoku, AN11 magic, AO11 Costas). No route should
fire falsely, and decisions should stay the union's except where a route is right.

**Verdict: confirmed.**

- No route fires on any of the 22 sources, so the combined decisions equal the union's recorded ones: Sudoku 10 / 10, magic squares 2 / 4, Costas 3 / 8.
- 0 wrong.
- Declines take at most 0.38 s.

**Shape-test classes.** Some of these sources carry unit clauses (Sudoku's clues, Costas's fixed prefixes, the magic encoding's s(0, 0) state), so the shape test classes them as "xor" and the linear rule runs first. It declines them, as the XOR recognition fails, and so do the tour route's tests (AP5). No colouring or graceful route is triggered.

## Protocol (`experiments/claude_ap10_portfolio_new.py`, frozen before the run)

- **Portfolio:** AO10's `one()`, i.e. AO9's shape-gated routes, then AO5's tour route.
- **Sources:** each family's 10 / 4 / 8 sources, regenerated with their frozen builds and blindings.
- **Union decisions:** each panel's recorded `eval.jsonl` on the same bytes.

Load average was about 23–24.

## Results

Results are in `experiments/results/ap10-portfolio-new/` (`run.json`, `run.jsonl`).

| family | sources | shape classes | portfolio fired | union decided | combined | wrong |
|---|---|---|---|---|---|---|
| AO4 Sudoku | 10 | xor ×10 | 0 | 10 | 10 | 0 |
| AN11 magic squares | 4 | xor ×4 | 0 | 2 | 2 | 0 |
| AO11 Costas | 8 | xor ×4, other ×4 | 0 | 3 | 3 | 0 |

**Slowest decline:** 0.38 s, from the linear rule's recognition attempt on the largest unit-bearing sources.

## Conclusion

AP10 is **confirmed**. The portfolio stays silent on the three newer families, adding no decision and none wrong.

The decisions it could add there would come from routes not yet in it: AO3's magic constructions and AP11's Costas constructions, which still lack recognizers working on blinded clauses. A cheaper XOR pre-test (checking for parity-expansion groups before the full recognition) would cut the 0.38 s decline.
