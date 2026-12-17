# AP2 — Golomb m = 10, L = 54 refuted with a checked v3 split certificate: 64 cases in 361 s, checked in 1,092 s (24 min in all)

Task (todo.md AP2, a checked UNSAT refutation): AN9's Golomb m = 10, L = 54 refuted with a checked certificate within
3,600 s, by splitting on the first marks (verifier v3 'split', one CDCL refutation per case) instead of one monolithic
CDCL run.

**Verdict: confirmed.**

- **Solving.** Splitting on the marks at positions 1–6 gives 64 cases. Each is refuted by V89 in 0.1–218 s, 360.7 s in total. Monolithic V89 did not finish in 600 s (AN9).
- **The certificate** is an `oracle-cert-3` split with 118,067 RUP lines in total.
- **Checking.** `verify_certificate_v3.check_split` accepts it in 1,092 s.
- **End to end** that is about 24 minutes, inside the 3,600 s budget.

## Method (`experiments/claude_ap2_golomb_split.py`)

- **Source:** AL4's `golomb(10, 54)` (33,028 clauses).
- **Split:** sep = x₁..x₆, i.e. whether positions 1–6 carry a mark, giving 2⁶ = 64 sign assignments.
- **Cases:** each is V89 on the source plus the case's units, with the remaining part of a 3,600 s budget.
- **Certificate:** the cases' learned-clause proofs, inline as sub-kind `rup`, with every case listing all source clauses.
- **Check:** v3's `check_split` verifies that the sigmas cover all 64 assignments, and checks each case's RUP proof on its normalized sub-CNF.

Results are in `experiments/results/ap2-golomb-split/run.json`, with per-case CPU and lines. Load average was about 26–27.

| | value |
|---|---|
| cases | 64 / 64 refuted |
| solve CPU | 360.7 s (hardest case 218.0 s) |
| proof lines | 118,067 |
| v3 check | ACCEPT, 1,092 s |

**Case structure.** Most cases are refuted almost at once, e.g. 1-line proofs when two early marks repeat a difference. The few cases with sparse early marks carry the search, the largest alone taking 218 s.

## Conclusion

AP2 is **confirmed**. Splitting on the first six positions turns Golomb m = 10, L = 54, unrefuted by monolithic CDCL in 600 s, into 64 small refutations totalling 6 minutes. Their v3 split certificate checks in about 18 minutes.

The check, which re-normalizes the source for each case, is now the cost. A hinted format or a shared normalization would cut it.
