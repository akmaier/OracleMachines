# AP8 — AO11's missed Costas prefix-UNSAT members refuted with checked RUP proofs in 3.2–3.7 s each

Task (todo.md AP8, a checked UNSAT refutation): AO11's missed prefix-UNSAT Costas members (n = 14, 15) refuted with
checked RUP proofs by V89 within 300 s each.

**Verdict: confirmed, far inside the budget.**

| n | prefix | V89 CDCL | proof lines | check (`verify_rup_array`) | total |
|---|---|---|---|---|---|
| 14 | 11 12 8 13 | 2.0 s | 2,398 | 1.7 s | **3.7 s** |
| 15 | 5 8 10 11 3 | 1.7 s | 1,622 | 1.5 s | **3.2 s** |

Both proofs are checked. The union timed out at 10 s on both (AO11), although plain V89 needs only about 2 s. As with AM2's Golomb case, this looks like a share of the union's 10 s clock rather than a CDCL limit.

## Method (`experiments/claude_ap8_costas_unsat.py`)

- **Formula:** AN4's `costas(n, prefix)` with AO11's prefixes, read from its manifest.
- **Refutation:** V89 CDCL in a 300 s slice.
- **Check:** the learned-clause proof is checked by `verify_rup_array` (AG4's checker, with `check_rup`'s acceptance).

Results are in `experiments/results/ap8-costas-unsat/run.json`. Load average was about 23.

## Conclusion

AP8 is **confirmed**. AO11's two missed Costas UNSAT members have checked RUP refutations in under 4 s each.

Together with AP11's constructions for the SAT side, every AO11 miss now has a checked answer: n = 14–16 plain (SAT, by construction) and n = 14, 15 prefix (UNSAT, here). The n = 16 prefix member was decided by the union itself.
