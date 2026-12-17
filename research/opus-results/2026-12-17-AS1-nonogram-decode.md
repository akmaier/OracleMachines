# AS1 — AR8's nonogram decoding: exact on every random board checked (n = 5–16), but not complete at every size; all-black and all-white boards are counterexamples

Task (todo.md AS1, all-size proof): AR8's nonogram decoding is complete for AP4's placement encoding at every board size
n ≥ 2. The kept lines should be exactly the 2n true ones, checked on fresh blindings of seeded solvable boards
n = 5–25.

**Verdict: refuted as an all-size statement; confirmed on random boards.**

- **Random boards.** On fresh blindings of seeded random boards, the decoded lines are exactly the 2n true lines (mapped back through the blinding) for every size that could be built, n = 5–16: 12 / 12. The route returns a checked model on all 12, at most 5.2 s for n = 16 with 713k clauses.
- **Size limit.** For n = 17–25 the encoding is estimated at 2.7M to 609M clauses, because the at-most-one binaries are quadratic in the up to 19,448 placements per line. Those boards were not built.
- **Counterexample.** On the all-black boards (n = 3, 5) and the all-white board (n = 4), the decoding declines with "placement variable in two lines". The route stays sound, since a decline is never wrong, but the claimed completeness fails.

## Case analysis (AP4's encoding; members must be placement literals, pairwise at-most-one, fixing one common set of the board width)

**True lines always pass.** A placement p occurs negated only in at-most-one binaries (¬p ∨ ¬p′) and channelling binaries (¬p ∨ ±cell). The at-least-one clause of line L has pairwise at-most-one members. Each member fixes exactly L's n cells, and distinct placements fix them differently.

**Other clause kinds:**

| Clause kind | Can it be accepted? |
|---|---|
| (b) at-most-one binaries {¬p, ¬p′} | ¬p is a placement literal only if every clause containing p is binary. That needs L = {p, p′}, so slack 1 with one run, i.e. clue [n − 1], and both cell clauses binary at every cell, i.e. complementary placements. That happens only at n = 2, so never for n ≥ 3. |
| (c) channelling binaries | The same condition on ¬p, so never for n ≥ 3. |
| (d) cell clauses (cell ∨ W_L) or (¬cell ∨ B_L) with at least 2 members | The cell literal fixes a placement of the crossing line L′, which no member from L fixes. Different fixed sets, so rejected. |
| (d) unit cell clauses (forced cells) | The exception. A forced cell gives a unit cell clause that is a placement-free "line". Its fixed set consists of the placements of both crossing lines, of size \|L′\| + 1 (or 2). |

**Why the exception breaks the decoding.** Single-placement lines force every cell they cross. On an all-black or all-white board, every cell yields such units, n² candidates of size 2 against 2n true lines of size n. For n ≥ 3 the most-common-size filter then keeps the spurious units and drops the true lines, which is why those boards decline. On the random boards checked, spurious units are rare or of a different size, so the filter keeps exactly the true lines.

**Possible repair, not implemented.** A variable fixed by some kept candidate is a cell, and cells never occur as members of a true line. So a candidate could be accepted only when none of its fixed variables is a member of any multi-member candidate. That rules out the forced-cell units, but it still needs a separate argument for boards in which every line has a single placement.

## Check (`experiments/claude_as1_nonogram_decode.py`)

Results are in `experiments/results/as1-nonogram-decode/run.json`. Load average was about 23.

| n | clauses | decoded lines | exact | route | route CPU |
|---|---|---|---|---|---|
| 5–10 | 401–7,458 | 2n | ✓ | SAT | ≤ 0.035 s |
| 11–13 | 25k–102k | 2n | ✓ | SAT | 0.13–0.60 s |
| 14–16 | 225k–713k | 2n | ✓ | SAT | 1.5–5.2 s |
| 17–25 | 2.7M–609M (estimated) | not built | | | |

The degenerate boards (all black n = 3, 5; all white n = 4; and a single black row n = 5, which decodes and is decided) were checked by hand, blinded with seed `t`.

## Conclusion

AS1 is **refuted as stated**. AR8's decoding recovers exactly the 2n lines on all random boards that could be built, but not on every board: forced-cell unit clauses can masquerade as lines. On degenerate boards where every line has a single placement they outnumber the true lines, and the route then declines.

Completeness at every size needs the repair above. The quadratic size of AP4's encoding, not the decoding, limits the checkable range to n ≤ 16.
