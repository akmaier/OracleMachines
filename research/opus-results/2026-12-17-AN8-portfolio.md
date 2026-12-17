# AN8 — a portfolio of the day's six routes in front of the union: +7 decisions where the union was recorded, all 120 XOR chains, 0 wrong; 2 of 57 declines exceed 0.2 s

Task (todo.md AN8): a portfolio of the day's routes in front of the union, on all panel sources. The routes are AK2 linear, AK6 Mycielski, AL8 clique, AL10 parity, AM12 graceful SAT, and AL3's TabuCol for colouring SAT. It should decide strictly more than the union, with 0 wrong and at most 0.2 s of added decline time per source.

**Verdict: partly confirmed.**

- **More decisions.** On the 10 families with complete union records, union + portfolio decides 86 against the union's 79. The portfolio also decides all 120 XOR-chain sources (AD4, AK2), for which the union is not recorded except AK5's 17 known misses.
- **Wrong answers:** 0.
- **Decline time.** The portfolio declines on 57 sources, and 2 of them exceed 0.2 s: the AK4 queens source `c83fedb2006f6801` at 0.225 s and AM4's n = 7 knight's tour at 0.34 s. Both are spent in the TabuCol route's structure recovery, or the parity route's width test, on large sources. The maximum is 0.34 s.

## Protocol (`experiments/claude_an8_portfolio.py`, frozen before the run)

**Portfolio order:** linear → Mycielski → clique → parity → graceful SAT → TabuCol. Each route has its own 10 s slice, and the first checked decision wins.

**The TabuCol route** recovers the colouring structure (AK6), runs `AL3.tabucol` with k colours and at most 3,000 iterations, and checks any colouring it finds as a model on every clause.

**Union decisions** are the panels' recorded v7k23 results on the same bytes. AD4 and AK2 have no complete union record and count as undecided.

**Sources (220):** AM9's 196, plus AM4 (5), AM10 (5) and AN4 (14). Load average was about 25.

## Results

Results are in `experiments/results/an8-portfolio/` (`run.json`, `run.jsonl`).

| family | sources | union | union + portfolio | portfolio fired (by route) |
|---|---|---|---|---|
| AD4 | 72 | (unrecorded; 17 known misses) | 72 | linear 72 |
| AK2 | 48 | (unrecorded) | 48 | linear 48 |
| AH4 Mycielski | 8 | 7 | **8** (+M6) | Mycielski 4, TabuCol 4 |
| AK4 queens | 8 | 5 | **6** (+Q8/9) | clique 2, TabuCol 4 |
| AK12 graceful cycles | 12 | 7 | **12** (+n = 9, 10, 13, 14, 16) | parity 6, graceful SAT 6 |
| AK11 random colourings | 20 | 20 | 20 | clique 7, TabuCol 10 |
| AI4, AJ4 van der Waerden | 18 | 14 | 14 | — |
| AL4 Golomb | 10 | 7 | 7 | — |
| AM4 knight's tours | 5 | 3 | 3 | — |
| AM10 graceful K_n | 5 | 2 | 2 | — |
| AN4 Costas | 14 | 14 | 14 | — |

**Totals (recorded families):** union 79, union + portfolio 86, wrong 0.

**Firings by route:** linear 120, TabuCol 18, clique 9, parity 6, graceful SAT 6, Mycielski 4.

**Decline time** (57 declines): maximum 0.34 s, with 2 over 0.2 s (0.225 s on a queens source, 0.34 s on AM4 n = 7 with 117,698 clauses). The others are at most 0.2 s.

**Why AM4 n = 6, 7 is not decided.** The AN3 tour route (Warnsdorff) is not part of this portfolio; AN3 found those tours instantly.

## Conclusion

AN8 is **partly confirmed**:

- **Confirmed:** the portfolio strictly increases the union's decisions, by 7 on the recorded families plus every affine chain, with no wrong answer.
- **Narrowly failed:** the 0.2 s decline budget holds on 55 of 57 declines. The two exceptions (0.225 s and 0.34 s) are large sources where structure recovery itself takes time.

Ordering the routes by a cheap width or clause-shape test first, or adding AN3's tour route, would address both.
