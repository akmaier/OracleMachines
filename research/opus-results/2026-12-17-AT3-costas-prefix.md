# AT3 — AO11's prefix (UNSAT) Costas members n = 13 and 16 refuted with checked RUP proofs in 0.17 s and 1.5 s

Task (todo.md AT3, checked UNSAT refutation): AO11's prefix (UNSAT) Costas members n = 13 and 16 (AP8 did 14 and 15),
refuted with checked RUP proofs by V89 plus `verify_rup_array` within 300 s each.

**Verdict: confirmed, far inside the bound.**

| n | clauses | V89 | proof lines | array check | total |
|---|---|---|---|---|---|
| 13 | 21,089 | UNSAT, 0.06 s | **1** (the empty clause: the prefix units already conflict under unit propagation) | ACCEPT, 0.11 s | 0.17 s |
| 16 | 49,478 | UNSAT, 0.76 s | 651 | ACCEPT, 0.73 s | 1.50 s |

The module is `experiments/claude_at3_costas_prefix.py`, run on the canonical sources (`AO11.instances`). Results are in `experiments/results/at3-costas-prefix/run.json`. Load average was about 25.

## Conclusion

AT3 is **confirmed**. All four of AO11's prefix members (n = 13–16, with AP8) now have small checked refutations. The n = 13 prefix is contradictory by unit propagation alone, so AR10's front check would also catch it if the input were large. That the union missed some of these members is a matter of its clock allocation (AP7, AR6), not of their difficulty.
