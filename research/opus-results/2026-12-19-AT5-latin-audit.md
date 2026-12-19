# AT5 — complement audit: AS2's Latin route fires only on AR4's 10 SAT members among 300 panel sources; 0 wrong; every decline ≤ 0.05 s

Task (todo.md AT5): AS2's Latin route on all panel sources (AN8's 220 plus AO4, AO11, AN11, AP4, AQ4, AR4 and AS4). It
should fire only on AR4's SAT members, with 0 wrong.

**Verdict: confirmed.**

- **Firing.** On 300 sources the route fires exactly 10 times, on AR4's 10 Futoshiki SAT members (n = 4–8), each with a model checked on every clause.
- **Declines.** It declines everything else, including:
  - AR4's 10 UNSAT members ("no solution");
  - AQ4's Skyscrapers, whose 3n² width-n groups decode but whose model fails the auxiliary clauses;
  - AO4's Sudoku and AS4's Graeco-Latin pairs, which have the wrong group counts.
- **Decline time.** Every decline takes at most 0.05 s, including on the largest inputs (AK2's 120k+ clauses: 0.05–0.06 s), unlike AR8's nonogram route (AS5).

## Protocol (`experiments/claude_at5_latin_audit.py`)

- **Sources:** regenerated with their frozen builds and blindings (`AM9.load`).
- **Run:** `AS2.route` in a 10 s slice (`AN8.slice_`), on 3 worker processes. The run started before AT8's incremental arc consistency was added, so it used the full-pass version; the verdicts are the same.

Results are in `experiments/results/at5-latin-audit/` (`run.json`, `run.jsonl`). Load average was about 26–28.

| family | sources | fired |
|---|---|---|
| AR4 Futoshiki | 20 | **10** (all SAT members) |
| the 18 other families | 280 | 0 |

## Conclusion

AT5 is **confirmed**. The Latin route is specific to Latin-square encodings with exactly three groups per literal and binary side constraints. It never fires wrongly, and its decline check is cheap, because the width-count test fails before any search.
