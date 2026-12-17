# AN7 — Q8 at 8 colours refuted by the 8-queens partition argument: a valid v13 certificate (327,567 lines), but 5,726 s to build and check, not 60 s

Task (todo.md AN7, checked UNSAT refutation): Q8 at 8 colours (AL2 / AM7's miss) is UNSAT because the board cannot be
split into 8 disjoint 8-queens solutions. The certificate is built from the 92 solutions plus an exact-cover refutation, and should be checked within 60 s.

**Verdict: the argument is confirmed as a checked certificate; the 60 s bound is refuted.**

- The v13 extended-RUP certificate is **accepted** by `verify_certificate_v13_array.check_extended`. It has 327,567 lines and 828 definitions.
- Build and check take 145.7 s + 5,580.4 s, about 95 minutes of CPU under load 22–23, against the 60 s target.
- Almost all the size comes from the onto lemmas ("every colour appears in every row"): 287,488 CDCL lines, PHP-sized per row and colour.

**Follow-ups:**

- **AP6** replaces the onto lemmas with Cook's extended-resolution reduction. That gives 92,943 lines, a 0.46 s build and an 87.8 s array check, which hinting cuts to 0.91 s.
- **AO6 / AQ12** generate hints on this certificate. That run is still going.

## Argument and certificate (`experiments/claude_an7_queens_partition.py`)

In an 8-colouring of Q8 every row is an 8-clique, so every colour appears exactly once per row. A colour class is then an 8-queens solution, and the board would be partitioned into 8 disjoint solutions out of the 92; the exact cover has none.

| part | lines |
|---|---|
| onto lemmas (CDCL per row and colour, with a guard) | 287,488 |
| class lemmas (8-queens backtracking tree per colour) | 16,456 |
| cover lemmas | 576 |
| disjointness lemmas (2,560 intersecting pairs) | 23,040 |
| exact cover (V89 over the u variables) | 7 |
| **total** | **327,567** (828 definitions s(a, σ), u(σ)) |

## Measurement

The module's own run hit its 60 s slice, and a first uncapped attempt was killed by an outer `timeout 1500`. The full cost was then measured with the module's `certificate()` and the same `check_extended` call, uncapped, in one process (scratch script, results in `experiments/results/an7-queens-partition/run.json`).

| | CPU |
|---|---|
| build | 145.7 s |
| array v13 check | 5,580.4 s |
| total | 5,726.2 s |
| verdict | ACCEPT |

## Conclusion

AN7 is **partly confirmed**. The 8-queens partition argument is a valid, machine-checked refutation of Q8 at 8 colours. As built here it is far too large for 60 s, because CDCL derives the PHP-like onto lemmas. AP6's extended-resolution onto lemmas reduce the cost by orders of magnitude.
