# AM2 — Golomb UNSAT misses refuted with checked certificates in 7.4 s (m = 8) and 92 s (m = 9), without symmetry breaking

Task (todo.md AM2): AL4's Golomb misses (m = 8, L = 33; m = 9, L = 43) are refuted with checked certificates within
120 s. The method named: break the reflection symmetry (a v13 definition of the mirrored ruler), then run CDCL on the
residual.

**Verdict: confirmed on the outcome; the symmetry breaking turned out unnecessary.**

| Instance | V89 CDCL | RUP proof lines | Check (`verify_rup_array`) | Total |
|---|---|---|---|---|
| m = 8, L = 33 | 3.0 s | 3,711 | 4.4 s | **7.4 s** |
| m = 9, L = 43 | 35.0 s | 15,899 | 57.5 s | **92.5 s** |

Both are within 120 s. A lex-leader reflection predicate barely helps: CDCL takes 2.05 s instead of 3.02 s, and 32.6 s instead of 35.0 s. So the v13 justification of the mirrored ruler was not built; it would need the mirrored counter registers re-derived, a counting-equivalence proof.

**Why the union missed m = 8, L = 33 at 10 s (AL4)** although plain V89 needs only 3 s: the union shares its clock among structural routes before and beside CDCL. Its CDCL component also runs v67's search variant, and the load was about 22.

## Protocol (`experiments/claude_am2_golomb_unsat.py`, frozen before the run)

The source is AL4's canonical `golomb(m, L)`.

| Arm | What runs | Clock |
|---|---|---|
| plain | V89 CDCL, then its learned-clause proof checked by `verify_rup_array` (AG4's checker, same acceptance as `verify_certificate.check_rup`) | 300 s CDCL cap |
| lex (informational) | V89 on the source plus a lex-leader predicate x₀..x_L ≤lex its mirror (an equality chain) | CDCL time only |

The lex predicate preserves satisfiability, but it is not justified inside any certificate here, so its proof is not used.

Results are in `experiments/results/am2-golomb-unsat/run.json`. Load average was about 22–25.

## Conclusion

AM2 is **confirmed on its outcome**. Both of AL4's Golomb UNSAT misses have RUP refutations checked within 120 s: 7.4 s for m = 8, L = 33 and 92.5 s for m = 9, L = 43.

The reflection symmetry breaking the row proposed is not needed; plain CDCL with a checked proof suffices. The union's 10 s miss on m = 8 is a clock-share effect, not a CDCL limit.
