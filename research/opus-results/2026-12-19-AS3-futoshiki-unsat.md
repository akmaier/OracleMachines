# AS3 — Futoshiki n = 9, 10 reversed-clue (UNSAT) members refuted with checked RUP proofs in ≤ 0.3 s each (n = 11 included: ≤ 3.5 s)

Task (todo.md AS3, checked UNSAT refutation): Futoshiki n = 9, 10 reversed-clue members (seeded as AR4, with the truth
from AR4's exhaustive search) refuted with checked RUP proofs (V89 plus `verify_rup_array`) within 60 s each.

**Verdict: confirmed.**

| Member | Truth by | Refutation | Check | Total |
|---|---|---|---|---|
| n = 9 | exhaustive search | 73 / 493 lines, V89 0.03 / 0.17 s | ACCEPT, 0.06 / 0.13 s | ≤ 0.30 s |
| n = 10 | exhaustive search | 34 / 84 lines, V89 0.03 / 0.05 s | ACCEPT, 0.11 / 0.09 s | ≤ 0.14 s |
| n = 11 (beyond the row) | k = 0 exhaustive; k = 1 checked V89 | 123 / 4,634 lines | ACCEPT, 0.17 / 1.39 s | ≤ 3.5 s |

The refutations were produced and checked inside AS9's generator (`experiments/claude_as9_futoshiki_large.py`, function `checked`) on each chosen UNSAT source, and recorded in `experiments/results/as9-futoshiki-large/manifest.json` (field `as3`).

## Conclusion

AS3 is **confirmed** with a wide margin. Futoshiki UNSAT members up to n = 11 have small RUP refutations, from 34 to 4,634 lines, that check in under 1.5 s. The union's n = 11 miss (AS9) is a matter of where CDCL sits in its plan, not of refutation difficulty.
