# AQ5 — complement audit: the magic-square route fires only on AN11's three SAT members among 254 sources (0 wrong)

Task (todo.md AQ5): AP3's magic-square route fires only on AN11's SAT members among all of today's panel sources (AM9's
196 + AM4, AM10, AN4, AO4, AO11, AP4), with 0 wrong and declines under 0.1 s.

**Verdict: confirmed on firing, narrowly missed on decline time.**

- **Firing.** On 254 sources the route fires exactly on AN11's orders 3, 4 and 5 (SAT, checked models in 0.01 / 0.12 / 0.75 s). It declines AN11's order 2 (UNSAT) and every other source.
- **Wrong answers:** 0.
- **Decline time:** 5 of 251 declines exceed 0.1 s, at most 0.162 s. Those are on large sources (the 15 × 15 nonograms and others) where the route's first group test scans many clauses.

## Protocol (`experiments/claude_aq5_magic_audit.py`)

| Item | Detail |
|---|---|
| Sources | AN8's 220 (AM9's 196 + AM4, AM10, AN4), plus AO4 (10), AO11 (8), AP4 (12) and AN11 (4) |
| Generation | regenerated with their frozen builds and blindings |
| Route | `AP3.route` in a 10 s slice; it fires when it returns a checked SAT |

Results are in `experiments/results/aq5-magic-audit/` (`run.json`, `run.jsonl`). Load average was about 26–27.

| family | sources | fired | result |
|---|---|---|---|
| AN11 magic squares | 4 | 3 | orders 3, 4, 5 SAT, checked; order 2 declined |
| all other families (14) | 250 | 0 | declined |

## Conclusion

AQ5 is **confirmed** for its firing pattern: the magic route fires only on magic-square SAT members and never wrongly. "Declines under 0.1 s" holds on 246 of 251 declines; the slowest is 0.16 s on the largest sources. A cheaper width pre-check (the exactly-one family must have width n² for an integer n) would cut those.
