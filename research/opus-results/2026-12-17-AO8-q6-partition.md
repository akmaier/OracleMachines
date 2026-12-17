# AO8 — Q6 at 6 colours by the 6-queens partition argument: checked in 4.6 s with v13 (AL2's symmetry certificate: 10.8 s)

Task (todo.md AO8, a checked UNSAT refutation): AK4's Q6 at 6 colours, by AN7's partition argument (6-queens solutions:
4, so no partition of the board into 6 of them), is checked faster than AL2's symmetry certificate (10.8 s).

**Verdict: confirmed.**

- **Size and acceptance.** The partition certificate has 28 definitions and 7,399 lines, and is accepted by v13.
- **Speed.** Build plus v13 check takes 4.6 s, against AL2's 10.8 s. With AK9's array checker the check alone takes 2.5 s.
- **Where the argument ends.** Q6 has only 4 six-queens solutions, and some cells lie in none of them. For such a cell the "cover" lemma is already the empty clause, so the disjointness and exact-cover steps are not needed. In AN7's terms the refutation ends at the cover stage.

## Certificate

The code is `experiments/claude_ao8_q6_partition.py`. It uses AN7's construction (`experiments/claude_an7_queens_partition.py`) with n = k = 6:

1. **Onto lemmas:** every colour appears in every row, from guarded V89 proofs of each row's 6-clique. These are 6,228 lines, the bulk of the certificate.
2. **Definitions:** s(a, σ) = "colour class a is solution σ" and u(σ) = "σ is used", for the 4 solutions: 28 definitions.
3. **Class lemmas:** each colour class is one of the 4 solutions, by the 6-queens backtracking tree: 918 lines.
4. **Cover lemmas:** 252 lines. For a cell in no solution, the per-colour lemma reads ¬x(v, a), and ALO(v) then gives the empty clause.

The exact-cover CDCL is skipped when the cover formula already contains an empty clause.

## Results

Results are in `experiments/results/ao8-q6-partition/run.json`. Load average was about 24–25.

| certificate | defs | lines | build | v13 check | array check | total (build + v13) |
|---|---|---|---|---|---|---|
| AO8 partition | 28 | 7,399 | 0.55 s | 4.06 s | 2.49 s | **4.6 s** |
| AL2 symmetry (for comparison) | 1,512 | 17,299 | — | 10.7 s | — | 10.8 s |

## Conclusion

AO8 is **confirmed**. The partition argument refutes Q6 at 6 colours with a certificate less than half the size of AL2's, checked in less than half the time.

The decisive fact is even simpler than "no partition into 6 solutions": some cells of the 6 × 6 board lie in no 6-queens solution at all. So once every colour class is forced to be a solution, those cells cannot be coloured.
