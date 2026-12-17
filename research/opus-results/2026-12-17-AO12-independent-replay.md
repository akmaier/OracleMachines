# AO12 — AN12's pure-enumeration certificates: v14 and the independent GF(2) checker agree on all 40 cases

Task (todo.md AO12): AN12's v14 certificates (s = 10–16, full-rank hulls, pure enumeration) replayed by AL6's independent
GF(2) checker with equal verdicts, plus 4 tampers each (end clause removed, X variable swapped).

**Verdict: confirmed.** The two checkers give equal verdicts on all 40 cases (8 certificates × 5 cases):

| Case | Both checkers |
|---|---|
| Originals | accept 8 / 8 |
| X reversed (acceptance-preserving control) | accept 8 / 8 |
| One end clause removed | reject 8 / 8 |
| X[0] replaced by a non-X variable | reject 8 / 8 |
| X truncated | reject 8 / 8 |

## Panel (`experiments/claude_ao12_independent_replay.py`)

**Certificates.** AN12's 8 UNSAT sources (s = 10, 12, 14, 16, 2 seeds each), regenerated, with the rule's v14 certificates. Every hull is full-rank, so there are no derived equations: the check enumerates all 2^s points of X against the end clauses.

**Tampers:**

- **end_clause_removed:** one end clause deleted from the source, which leaves one point uncovered;
- **x_var_replaced:** X[0] replaced by a variable outside the end clauses, so no end clause lies over X;
- **x_truncated:** X without its last variable, so the end clauses are no longer over X;
- **x_reversed:** X reversed; acceptance-preserving.

## Results

Results are in `experiments/results/ao12-independent-replay/` (`run.json`, `run.jsonl`). Load average was about 25.

| kind | n | v14 accepts | independent accepts | equal |
|---|---|---|---|---|
| original | 8 | 8 | 8 | 8 |
| x_reversed (control) | 8 | 8 | 8 | 8 |
| end_clause_removed | 8 | 0 | 0 | 8 |
| x_var_replaced | 8 | 0 | 0 | 8 |
| x_truncated | 8 | 0 | 0 | 8 |

**Cost on the originals** (v14 / independent): s = 10: 0.03 / 0.03 s; s = 12: 0.10 / 0.08 s; s = 14: 0.36 / 0.31 s; s = 16: 1.51 / 1.15 s.

## Conclusion

AO12 is **confirmed**. The degenerate case of the GF(2) cover certificate, with no derived equations and a pure 2^s enumeration against the end clauses, is accepted identically by v14 and by the independently written checker. Both reject all three corrupting tampers and accept the control.
