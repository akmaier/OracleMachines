# AQ8 — order-6 magic square by LUX: the route solves the blinded source in 4.1 s; the union times out

Task (todo.md AQ8): AP3's route extended to orders n ≡ 2 (mod 4) with the LUX construction. AN11's encoding at order 6
should be decoded and solved from blinded clauses within 10 s, with the union's result on the same source for comparison.

**Verdict: confirmed.**

| Solver | Result on the blinded order-6 source (263,132 clauses) |
|---|---|
| Route with LUX | **model in 4.06 s, checked on every clause** |
| Frozen union | timeout at 10 s |

## Change

**Conway's LUX method** (`lux(n)` in `experiments/claude_ap3_magic_route.py`, used by `construct()` for n ≡ 2 mod 4 with n ≥ 6):

1. Take k = n/2 and m = (k − 1)/2, and build a Siamese square S of order k.
2. Lay out a pattern of m + 1 rows of L, one row of U, then rows of X, and swap the middle L with the U below it.
3. Fill each 2 × 2 block from base b = 4(S[i][j] − 1) with its letter's pattern:

   | Letter | Block |
   |---|---|
   | L | (4 1 / 2 3) |
   | U | (1 4 / 2 3) |
   | X | (1 4 / 3 2) |

Magic was verified directly for n = 6, 10 and 14.

## Run (`experiments/claude_aq8_magic_lux.py`)

The source is AN11's `magic(6)`, blinded with seed `aq8:blind:` + canonical hash. The route ran in a 10 s slice, and the union (v7k23) ran on the same bytes with its 10 s clock. Results are in `experiments/results/aq8-magic-lux/run.json`. Load average was about 24.

| | result | CPU |
|---|---|---|
| route (decode + LUX + model check) | **SAT, checked** | 4.06 s |
| union v7k23 | timeout | 10.0 s |

The square (order 6, M = 111):

| | | | | | |
|---|---|---|---|---|---|
| 32 | 29 | 4 | 1 | 24 | 21 |
| 30 | 31 | 2 | 3 | 22 | 23 |
| 12 | 9 | 17 | 20 | 28 | 25 |
| 10 | 11 | 18 | 19 | 26 | 27 |
| 13 | 16 | 36 | 33 | 5 | 8 |
| 14 | 15 | 34 | 35 | 6 | 7 |

## Conclusion

AQ8 is **confirmed**. With LUX added, the magic route covers every order n ≥ 3 (AQ1). On the blinded order-6 source it returns a checked model in 4.1 s, where the frozen union times out.
