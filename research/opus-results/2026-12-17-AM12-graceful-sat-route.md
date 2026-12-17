# AM12 — a graceful-cycle SAT route decides all six SAT members (C16 included) in ≤ 0.05 s with checked models

Task (todo.md AM12, SAT recovery): a graceful-cycle SAT route, AL10's recognizer plus AL3's alternating labelling as the
model, decides AK12's six SAT sources, including the union's miss C16, in under 0.1 s each with checked models.

**Verdict: confirmed.**

- All six SAT sources (n = 7, 8, 11, 12, 15, 16) get a model, checked on every clause of AK12's exact blinded bytes (sha256 = manifest), in 0.003–0.051 s.
- The route declines the six UNSAT members (n ≡ 1, 2 mod 4).
- Nothing is wrong.

## Route (`experiments/claude_am12_graceful_sat_route.py`, frozen before the run)

1. **Recognize.** AL10's `recognize`, from blinded clauses, gives n, the cycle order and the x / y literal maps.
2. **Label.** If n ≡ 0, 3 (mod 4), assign `AL3.graceful_labels(n)` along the recognized cycle: vertex order[i] gets f[i]. Otherwise decline.
3. **Model.**
   - x literal of (v, f[v]) true, the vertex's other x literals false;
   - y literal of (edge i, |f[i] − f[i+1]|) true, the edge's other y literals false.

   The model is evaluated on every clause, inside one 10 s CPU slice.

## Results

Results are in `experiments/results/am12-graceful-sat-route/` (`run.json`, `run.jsonl`). Load average was about 23–26.

| n | truth | route | labels along the cycle | CPU |
|---|---|---|---|---|
| 7 | SAT | **SAT, checked** | 0 7 1 6 2 4 3 | 0.003 s |
| 8 | SAT | **SAT** | 0 8 1 7 2 5 3 4 | 0.006 s |
| 11 | SAT | **SAT** | 0 11 1 10 2 9 3 7 4 6 5 | 0.013 s |
| 12 | SAT | **SAT** | 0 12 1 11 2 10 3 8 4 7 5 6 | 0.018 s |
| 15 | SAT | **SAT** | 0 15 1 14 … 4 10 … 7 | 0.051 s |
| **16** | SAT | **SAT** (union miss) | 0 16 1 15 2 14 3 13 4 11 5 10 6 9 7 8 | 0.046 s |
| 9, 10, 13, 14 | UNSAT | declined | — | ≤ 0.024 s |
| 5, 6 | UNSAT | declined | — | — |

## Conclusion

AM12 is **confirmed**. Together with AL10's parity route (UNSAT), the graceful-cycle family is now decided completely and checked on every member of AK12's panel:

- **UNSAT:** v13 certificates in at most 1.2 s;
- **SAT:** constructed models in at most 0.05 s.

That includes all five of the union's misses: n = 9, 10, 13 and 14 (UNSAT) and 16 (SAT).
