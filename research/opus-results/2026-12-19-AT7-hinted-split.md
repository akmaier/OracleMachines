# AT7 — a hinted split format (verifier v17) checks AP2's 64-case Golomb certificate in 23.7 s (v3: 1,098 s, v16: 518 s); tampered copies are rejected with v3's reasons; v16's time is per-line propagation, 64% of it in one case

Task (todo.md AT7, an AR7 / AS7 follow-up):

1. Where do v16's 518 s go on AP2's 64-case certificate (per-case propagation vs setup, by profiling)?
2. A hinted split format (per-case LRAT-style hints from AN6's generator, in a new verifier file) accepted in under 60 s, with v3's verdicts on the tampered copies.

**Verdict: confirmed.**

## Profile (v16's State, one pass)

| part | CPU |
|---|---|
| setup: the normalized source's watch lists and level-0 trail, built once | **0.15 s** |
| per-case work: units + proof lines, propagation per line, undo | **544.5 s** |
| of which the single largest case (46,788 lines) | **348.7 s** (64%) |

v16's cost is therefore entirely unit propagation over the 33k-clause source for each proof line. The setup it saves is negligible, as AS7 suspected.

## Hinted format (`verifier/verify_certificate_v17.py`, new file; v1–v16 unchanged)

- **Format:** `oracle-cert-17`, kind `split_hinted`, with `cases` [{sigma, proof: [[clause, hints], …]}].
- **Clause ids per case:** the source's clauses in file order (1..m), then the sigma units, then the proof lines. This is v13_hints' numbering, without definitions.
- **Acceptance:**
  - coverage and sigma checks as in v3 / v15;
  - per case, `verify_certificate_v13_hints.check_hinted` on the source plus the sigma units. A line is accepted only if propagation over exactly its hinted clauses reaches a conflict.
- **Hints:** produced by AN6's `hint_fast` per case.

| | value |
|---|---|
| hint generation (64 cases, 118,067 lines) | 814.0 s |
| **v17 check from file** | **ACCEPT, 23.7 s** (rc 0) |
| v3 / v15 / v16 on the unhinted certificate | 1,098 / 608 / 518 s |

## Tampered copies

| copy | v17 | v3 (AR7) |
|---|---|---|
| drop_case | reject: "sigmas cover 63 of 64", 22.7 s | same reason, 995 s |
| no_empty (case 0's last line removed) | reject: "case 0: no empty clause", 8.3 s | same reason, 643 s |
| sigma_order (case 0 reversed) | reject: "case 0: sigma does not assign sep in order", 0.0 s | same reason |
| bad_hint (a hint in the largest case's last line pointing at another clause) | reject: "line 46787: hint 2 is satisfied", 8.0 s | — (v3 has no hints) |

The script is `experiments/claude_at7_hinted_split.py`. Results are in `experiments/results/at7-hinted-split/run.json`. Load average was about 23–25.

## Conclusion

AT7 is **confirmed**. With per-line hints, the 64-case split certificate checks in 23.7 s, 46× faster than v3 and well under 60 s, and every tampering is rejected. The cost moves to the producer: 814 s of hint generation, about 2.4× the 336 s solve. S19-16 applies the same format to AR12's 8-position certificate.
