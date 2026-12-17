# AP6 — Q8 / 8 without the CDCL onto lemmas: Cook's ER pigeonhole reduction cuts AN7's certificate from 327k to 93k lines (build 0.5 s); v13 check 88 s; hinted check 0.9 s

Task (todo.md AP6): AN7's Q8 certificate without the PHP-sized onto lemmas. An extended-resolution counting proof of
"every colour appears in every row" (row cliques) should bring the certificate under 50k lines and its check under 60 s.

**Verdict: partly confirmed.**

| | AN7 | AP6 |
|---|---|---|
| Onto lemmas | 287k CDCL lines | **52,864** ER lines |
| Whole certificate | 327k lines | **92,943** lines (15,164 definitions) |
| Build | 131 s | **0.46 s** |
| Verdict (array v13) | | accepted |

**Both thresholds are missed.**

- **Line count.** The other parts of AN7's certificate alone take about 40k lines, so "under 50k" would need onto lemmas under 10k. Cook's reduction costs about 826 lines per (row, colour).
- **Check time.** The array v13 check takes 87.8 s under load 22, against the 60 s target.

**With AN6's hints** (generated in 120 s), `verify_certificate_v13_hints` accepts the same certificate in 0.91 s.

## Construction (`experiments/claude_ap6_queens_onto_er.py`)

The onto lemma (OR_c x((r, c), a)) is derived for each row r and colour a. It is guarded by G = [x((r, c), a) for c], because without colour a the row's 8 cells would need 7 colours.

| Pigeonhole part | In the colouring CNF |
|---|---|
| Pigeons | the row's cells |
| Holes | the colours other than a |
| Pigeon clauses | the source's at-least-one clauses (⊆ … ∨ G) |
| Hole clauses | the row clique's edge clauses |

One step of Cook's reduction goes from m holes and m + 1 pigeons to m − 1 holes and m pigeons. H is the last hole and P the last pigeon.

- **Definitions:** t(i, j) = AND(p(i, H), p(P, j)) and q(i, j) = OR(p(i, j), t(i, j)).
- **Pigeon lines:** (OR_j q(i, j) ∨ G) is RUP. With all q false, the previous pigeon clause forces p(i, H); every t(i, j) false then forces ¬p(P, j); P's pigeon clause forces p(P, H); and the hole-H clause conflicts.
- **Hole lines,** per j and i < k: (¬q(i, j) ∨ ¬p(k, j)), (¬q(k, j) ∨ ¬p(i, j)) and (¬q(i, j) ∨ ¬q(k, j)), each RUP from the previous level's hole clauses and the definitions.
- **End:** after the last step (1 hole, 2 pigeons), G is RUP.

That is 3·C(m, 2)·(m − 1) + m lines per step, 826 lines and 224 definitions per (row, colour). Everything else is AN7's certificate unchanged: class lemmas, cover, disjointness and the exact cover.

## Results

Results are in `experiments/results/ap6-queens-onto-er/` (`run.json`, `hinted.json`). Load average was about 22–23.

| part | lines |
|---|---|
| onto (ER, 64 × 826) | 52,864 |
| class lemmas | 16,456 |
| cover | 576 |
| disjointness | 23,040 |
| exact cover (V89) | 7 |
| **total** | **92,943** |

| check | CPU | verdict |
|---|---|---|
| v13 array (`check_extended`) | 87.8 s | ACCEPT |
| AN6 hint generation | 119.9 s | — |
| v13 hinted (`check_hinted`) | **0.91 s** | ACCEPT |

## Conclusion

AP6 is **partly confirmed**. A polynomial extended-resolution counting proof replaces AN7's CDCL onto lemmas: 3.5× fewer lines in total, and the build drops from 131 s to 0.5 s.

The 50k-line and 60 s goals are missed. The disjointness (23k) and class (16k) parts plus the ER onto lemmas (53k) keep the plain RUP check at 88 s. Hinting brings the check to under 1 s, at 2 minutes of hint generation.

Getting under 50k lines would need both:

- onto lemmas for one colour per row, the rest following by a symmetry argument the verifier cannot express;
- a cheaper disjointness encoding.
