# AT12 — AS1's repair in AR8's nonogram decoding: degenerate boards decided (12 / 12), random boards still exact (12 / 12), AP4's firing unchanged

Task (todo.md AT12): add AS1's repair to AR8's decoding. A candidate is kept only if none of its fixed variables is a
member of a multi-member candidate, and boards where every line has one placement are handled by the units. Then
all-black / all-white boards n = 3–8 should be decided, AS1's random boards n = 5–16 should stay exact, and AS5's
firing should be unchanged.

**Verdict: confirmed.**

| Check | Result |
|---|---|
| Degenerate boards: all black and all white, n = 3–8, blinded with seed `at12:<kind>:<n>` | All 12 decided **SAT** with checked models in ≤ 3 ms. They had declined in AS1. |
| AS1's random boards n = 5–16 (same seeds) | Still decoded exactly: 12 / 12 lines equal to the true 2n, all SAT, ≤ 5.8 s |
| AP4's 12 sources | Firing unchanged: the 6 solvable members SAT, the 6 count-mismatch members declined, 0 wrong |

## Change (`experiments/claude_ar8_nonogram_route.py`, marked AT12)

1. **Before the width filter,** drop every candidate one of whose fixed variables is a member of a multi-member candidate. A true line's fixed variables are cells, and cells are never members of a valid multi-member candidate. A forced-cell unit fixes placements of the crossing lines, so it is dropped whenever those lines have more than one placement.
2. **When decoding still declines,** try unit propagation alone. A full assignment that satisfies every clause is answered SAT. This covers boards where every line has a single placement: there, the units are all at-least-one clauses with one placement, and the channels fix every cell.

Both steps are sound, because the answer is always a checked model. Only the decline rate changes.

## Results

Results are in `experiments/results/at12-nonogram-repair/run.json`, from `experiments/claude_at12_nonogram_repair.py`. Load average was about 25–28.

| set | boards | decided | exact decoding | note |
|---|---|---|---|---|
| all black n = 3–8 | 6 | 6 SAT | — | via unit propagation |
| all white n = 3–8 | 6 | 6 SAT | — | via unit propagation |
| AS1 random n = 5–16 | 12 | 12 SAT | 12 / 12 | 0.002–5.85 s |
| AP4 panel | 12 | 6 SAT (solvable) | — | count-mismatch declined, 0 wrong |

## Conclusion

AT12 is **confirmed**. With the member filter and the unit-propagation fallback, AS1's counterexamples are decided, and nothing changes on random boards or on AP4's panel.

Whether a mixed board can still fool the width filter is not proved here. Such a board would have some single-placement lines, whose forced-cell units now survive only if every crossing line also has a single placement. Even then the route would at worst decline, never answer wrongly.
