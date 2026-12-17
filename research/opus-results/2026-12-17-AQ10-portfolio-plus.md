# AQ10 — complement audit: with the magic and Costas routes added, each fires only on its own family's SAT members; decisions grow by exactly 5, 0 wrong

Task (todo.md AQ10): the portfolio with AP3's magic and AQ9's Costas routes added, on all panel sources. Each new route
should fire only on its own family's SAT members, decisions should grow by exactly those, with 0 wrong.

**Verdict: confirmed.** On 254 sources the new routes fire 11 times, every one on its own family's SAT members:

| Route | Firings |
|---|---|
| Magic | 3: AN11 orders 3, 4, 5 |
| Costas | 8: AN4 n = 6, 9, 10, 11, 12 and AO11 n = 14, 15, 16 |

Nothing else fires, and the combined result has 0 wrong.

**Decisions grow by exactly the firings on otherwise-undecided sources:**

- AN11: +2 (orders 4 and 5; order 3 was already decided by the union).
- AO11: +3 (n = 14, 15, 16).
- AN4: +0 (the union had already decided all of it).

Every other family is unchanged from AO10's portfolio.

## Protocol (`experiments/claude_aq10_portfolio_plus.py`)

- **Sources:** AN8's 220 plus AO4 (10), AO11 (8), AP4 (12) and AN11 (4), regenerated with their frozen builds and blindings.
- **Routes:** AO10's portfolio runs first (shape-gated routes and AO5's tour route). If it declines, the magic route runs, then the Costas route, each in its own 10 s slice.
- **Combined decision:** a correct portfolio answer or a recorded union decision.

Results are in `experiments/results/aq10-portfolio-plus/` (`run.json`, `run.jsonl`). Load average was about 22–23.

| family | sources | union | combined (AQ10) | AO10's combined | new routes fired |
|---|---|---|---|---|---|
| AN11 magic | 4 | 2 | **4** | 2 | 3 (magic) |
| AO11 Costas | 8 | 3 | **6** | — | 3 (Costas) |
| AN4 Costas | 14 | 14 | 14 | 14 | 5 (Costas) |
| AO4, AP4 | 22 | 18 | 18 | — | 0 |
| the 12 others | 206 | 65 | 194 | 194 | 0 |
| **total** | 254 | 102 | **236** | | 11 |

236 = AO10's 210 on its sources, plus the union's 21 on AO4 / AO11 / AP4, plus the 5 new decisions.

## Conclusion

AQ10 is **confirmed**. Adding the magic and Costas routes extends the portfolio exactly where intended: five more decisions, all checked SAT models, with no firing outside the routes' families and no wrong answer.

The remaining misses on these panels:

| Family | Missed | Note |
|---|---|---|
| AJ4 | 4 | |
| AK4 | 2 | |
| AL4 | 3 | |
| AM10 | 3 | |
| AO11 | 2 | |
| AP4 | 4 | Decided by AQ2 / AQ3 outside the portfolio |
