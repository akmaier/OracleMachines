# AT9 — Graeco-Latin orders 8 and 9 through the frozen union: all four SAT members time out (the miss beyond order 7 is confirmed); V89 does not refute order 6 within 3,600 s

Task (todo.md AT9, AS4 continuation): Graeco-Latin order 8 (a GF(8) pair) and order 9 SAT members through the frozen union, to confirm the first miss beyond 7, and the order-6 gap measured with V89 on order 6 without givens for 3,600 s.

**Result.**

| member | clauses | v7k23 |
|---|---|---|
| order 8, k = 0 / 1 (givens from a GF(8) pair, x³ + x + 1) | 140,176 | **timeout / timeout** |
| order 9, k = 0 / 1 (givens from (r + c, 2r + c) mod 9) | 280,440 | **timeout / timeout** |

- **The union misses 0 / 4,** consistent with AS4's misses at order 7. The first miss for Graeco-Latin SAT stays at order 7, and orders 8 and 9 are misses too.
- **Order-6 gap.** V89 on AS4's order-6 no-pair source (26,136 clauses, canonical) ran **3,602.8 s without a result**. Tarry's theorem (no orthogonal pair of order 6) remains out of reach for CDCL in an hour.
- **Related:** S19-17 runs AT2's generalised Latin route on these four sources with a 600 s cap. The order-8 k = 0 member times out at 600 s, and the rest are still running.

## Protocol (`experiments/claude_at9_graeco_large.py`, manifest committed before evaluation)

- **Instances.** Seeds `at9:<n>:<k>`. The pair is scrambled by seeded row, column and two symbol permutations, and n cells are given. The encoding and its checks are AS4's.
- **Blinding:** seed `at9:blind:<canonical hash>`.
- **Run:** one 10 s clock per source, with v11 replay.
- **Gap run:** `… gap`.

Results are in `experiments/results/at9-graeco-large/` (`manifest.json`, `eval.json`, `gap.json`).
