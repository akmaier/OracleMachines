# AM6 — hinted certificates bring AK7's three j = 3 lifts and AL2's Q6 under 0.32 s each (v13: 9–11 s)

Task (todo.md AM6): AL7's hinted format brings AK7's three j = 3 lifts (10.4–16.3 s) and AL2's Q6 certificate (10.7 s)
under 1 s each, with equal verdicts.

**Verdict: confirmed.** All four hinted checks finish in 0.19–0.31 s, a 36–58× speed-up over v13's `check_rup` (9.3–11.1 s here). All verdicts are ACCEPT and equal.

## Method

The code is `experiments/claude_am6_hinted_lifts.py`.

- **Hints:** AL7's generator (propagation with reason tracking, antecedents in trail order), run offline per certificate.
- **Checks:** v13 `check_extended` against the hinted checker (`verifier/verify_certificate_v13_hints.py`), both in-process.
- **One fix on the way.** AL2's certificate defines AND gates with a repeated literal (p = x(c,a) ∧ x(c,a) for a row-0 cell). The first run stopped there: the hint generator and the hinted checker counted the repeated literal twice, so a unit clause looked non-unit. Both now count a repeated literal once (commit "v13-hints: a literal repeated in a clause counts once"). That is a sound reading, and AI8's certificates have no repeats, so AL7's results are unaffected.

## Results

Results are in `experiments/results/am6-hinted-lifts/run.json`. Load average was about 24.

| certificate | lines | hints | hint generation | v13 | hinted | speed-up |
|---|---|---|---|---|---|---|
| AK7 μ³(C9), 5 colours | 27,151 | 140,916 | 39.9 s | 9.48 s | **0.218 s** | 43.5× |
| AK7 μ³(K4), 6 colours | 35,491 | 190,075 | 58.0 s | 11.07 s | **0.309 s** | 35.8× |
| AK7 μ³(Petersen), 5 colours | 37,291 | 202,866 | 94.5 s | 9.26 s | **0.222 s** | 41.8× |
| AL2 Q6, 6 colours | 17,299 | 140,934 | 16.1 s | 11.00 s | **0.190 s** | 57.9× |

## Conclusion

AM6 is **confirmed**. With LRAT-style hints, the three lifted refutations that missed AK7's 10 s clock, and AL2's Q6 symmetry certificate, check in at most 0.31 s with equal verdicts.

The checking cost moves into a one-time hint generation of 16–95 s per certificate.
