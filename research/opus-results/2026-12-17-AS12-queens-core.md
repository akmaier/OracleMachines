# AS12 — Q8 / 8 certificate with a disjointness core: 72,521 lines (< 75k), array check 37.7 s, hinted check 0.58 s

Task (todo.md AS12, an AP6 follow-up): the disjointness part derived per intersecting pair in one RUP line instead of
8 + 1 lines, and class lemmas pruned. The certificate should be under 75k lines, with array-check and hinted-check CPU
reported.

**Verdict: confirmed on the target (72,521 lines, ACCEPT), by a different reduction than proposed.**

**The proposed one-line derivation does not hold.** With u(σ) and u(τ) both true, neither definition becomes unit, since u is an OR over the 8 colours. So the per-colour lines (¬s(a, σ) ∨ ¬u(τ)) remain necessary.

**What was done instead.** The exact cover is refuted over an unsatisfiable core of the disjointness pairs. Only those pairs get lemmas.

- **The core.** Start from all 2,560 intersecting pairs, shuffled with `random.Random(0)`. Drop chunks with halving sizes while V89 still refutes the 64 cover clauses plus the remaining pairs. This leaves **265 pairs**, found in 12.5 s.
- **Cost.** Disjointness drops from 23,040 to 2,385 lines. The exact-cover refutation grows from 7 to 240 lines.
- **Everything else** is AP6's certificate unchanged; class-lemma pruning was not needed.

| | AN7 | AP6 | **AS12** |
|---|---|---|---|
| onto lemmas | 287,488 (CDCL) | 52,864 (ER) | 52,864 (ER) |
| class lemmas | 16,456 | 16,456 | 16,456 |
| cover | 576 | 576 | 576 |
| disjointness | 23,040 | 23,040 | **2,385** (265 core pairs) |
| exact cover | 7 | 7 | 240 |
| **total lines** | 327,567 | 92,943 | **72,521** |
| build | 145.7 s | 0.46 s | 12.96 s (incl. 12.5 s core) |
| array v13 check | 5,580 s | 87.8 s | **37.7 s**, ACCEPT |
| AN6 hints + hinted check | — | 120 s + 0.91 s | 53.7 s + **0.58 s**, ACCEPT |

Results are in `experiments/results/as12-queens-core/run.json`, from `experiments/claude_as12_queens_core.py`. Load average was about 23.

## Conclusion

AS12 is **confirmed on its targets**: under 75k lines, and both checks accept. Cutting the disjointness lemmas to an unsatisfiable core of the exact cover removes 90% of that part.

The plain array check, at 37.7 s, now also falls under the original 60 s goal of AN7 and AP6. The build plus check total is 50.7 s, so Q8 at 8 colours now has an end-to-end checked refutation within a minute.
