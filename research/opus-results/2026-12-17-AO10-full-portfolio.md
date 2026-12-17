# AO10 — the full portfolio in front of the union: +9 decisions on the recorded families (AM4's tours included), all 120 XOR chains, 0 wrong; nothing for magic squares

Task (todo.md AO10, a complement audit): the full portfolio (AN8's six routes plus AN3's tour and AO3's magic routes) in
front of the recorded union, on all panel sources. Decisions should grow by exactly the new routes' families' misses,
with 0 wrong.

**Verdict: confirmed for the routes that exist.** The magic-square route was not built (AO5).

- **Over the 12 families with a recorded union** (all except AD4 / AK2), union + portfolio decides 90, against the union's 81:

  | Family | Added | Route |
  |---|---|---|
  | AH4 | +1 | Mycielski (M6) |
  | AK4 | +1 | TabuCol (Q8/9) |
  | AK12 | +5 | parity and graceful SAT (n = 9, 10, 13, 14, 16) |
  | AM4 | +2 | tour (n = 6, 7) |

- **AD4 / AK2:** all 120 XOR-chain sources are decided by the linear route. The union has no complete record there; AK5 showed it misses at least 17 of AD4's.
- **No wrong answers.** The added decisions are exactly the misses inside the routes' families.
- **AN11 magic squares:** nothing added (orders 4 and 5 stay missed), as expected without a magic route.

## Protocol (`experiments/claude_ao10_full_portfolio.py`, frozen before the run)

- **Portfolio.** AO9's shape-gated routes run first: xor → linear; colouring → Mycielski, clique, TabuCol; graceful → parity, graceful SAT. Then AO5's tour route on every source. Each route has its own 10 s slice, and the first checked decision wins.
- **Union decisions** are the panels' recorded v7k23 results on the same bytes.
- **Sources:** AN8's 220 plus AN11's 4.

Load average was about 22.

## Results

Results are in `experiments/results/ao10-full-portfolio/` (`run.json`, `run.jsonl`).

| family | sources | union | union + portfolio | added |
|---|---|---|---|---|
| AD4 | 72 | (unrecorded) | 72 | 72 (linear) |
| AK2 | 48 | (unrecorded) | 48 | 48 (linear) |
| AH4 | 8 | 7 | 8 | +1 |
| AK4 | 8 | 5 | 6 | +1 |
| AK12 | 12 | 7 | 12 | +5 |
| AM4 | 5 | 3 | 5 | +2 |
| AI4, AJ4, AK11, AL4, AM10, AN4, AN11 | 76 | 61 | 61 | 0 |

**Totals:** union 81, union + portfolio 210 (of which 120 are AD4 / AK2), wrong 0.

**Firings by route:** linear 120, TabuCol 18, clique 9, parity 6, graceful SAT 6, Mycielski 4, tour 3.

**Slowest decline:** 0.38 s. Most of it is the tour route's own structure test on large non-tour sources, which runs after the shape-gated routes on every source.

## Conclusion

AO10 is **confirmed** for the routes that exist. In front of the union they add exactly their families' misses: M6, Q8/9, graceful n = 9, 10, 13, 14, 16, and the tours n = 6, 7, plus every affine chain, with no wrong answer.

The magic-square misses (orders 4, 5) remain, because the magic route does not exist yet (AP3).
