# AR2 — Costas orders 7, 8 and 13 closed by backtracking: the route now decides every plain (SAT) member of AN4 and AO11 (11 / 11), 0 wrong

Task (todo.md AR2, SAT recovery): AQ9's declines at orders 7, 8 and 13 closed by further constructions, so that AN4
n = 7, 8 and AO11 n = 13 plain are decided from blinded clauses within 10 s with checked models.

**Verdict: confirmed, with backtracking instead of the algebraic constructions.**

- A backtracking search over the difference triangle (`AQ9.search`) finds a Costas permutation in milliseconds:

  | Order | Search time |
  |---|---|
  | 7 | < 1 ms |
  | 8 | < 1 ms |
  | 13 | 15 ms |

- **Change:** `AQ9.costas_of` now falls back to the search for orders n ≤ 13 without a construction. Algebraic constructions still come first, so AQ9's earlier results are unchanged.
- **Result.** On AQ9's 22 blinded sources, the route decides AN4 n = 7 and 8 and AO11 n = 13 plain with checked models in 0.006 / 0.009 / 0.095 s. In total it now fires on all 11 plain members (n = 6–16) and on none of the 11 prefix (UNSAT) members. 0 wrong.

**Deviation from the row.** The row proposed Golomb G2 over GF(9) / GF(16) with corner removals. Plain backtracking already takes well under 10 s at these orders, so it was used instead. Order 19 is out of reach for it (no result within 5 minutes), and order 20 was not reached in that run. So the algebraic constructions stay the way forward beyond 18.

## Results

The module is `experiments/claude_ar2_costas_orders.py`, with the search in `experiments/claude_aq9_costas_route.py`. Results are in `experiments/results/ar2-costas-orders/run.json`. Load average was about 22.

| family | n | plain (SAT) | prefix (UNSAT) |
|---|---|---|---|
| AN4 | 6, 9–12 | SAT (constructions, as AQ9) | declined |
| AN4 | **7, 8** | **SAT**, 0.006 / 0.009 s (search) | declined |
| AO11 | **13** | **SAT**, 0.095 s (search) | declined |
| AO11 | 14–16 | SAT (constructions, as AQ9) | declined |

| | Count |
|---|---|
| Sources | 22 |
| Fired | 11 |
| Wrong | 0 |
| SAT members missed | none |

## Conclusion

AR2 is **confirmed**. With AR1's complete recognition and a backtracking fallback, the Costas route decides every SAT member of both Costas panels from blinded clauses in under 0.25 s, each with a checked model. The prefix (UNSAT) members remain for CDCL (AP8, AQ6).
