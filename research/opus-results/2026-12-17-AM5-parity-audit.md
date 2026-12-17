# AM5 — complement audit: the parity route fires only on graceful cycles and changes exactly the union's four UNSAT misses

Task (todo.md AM5): AL10's parity route as a union member declines on every non-graceful source of today's panels (AH4,
AI4, AJ4, AK4, AL4, AK11) in under 10 ms each, and changes only AK12's UNSAT decisions (n = 9, 10, 13, 14).

**Verdict: confirmed.** On 76 sources:

| Result | Detail |
|---|---|
| Fired | 6 times, all on AK12's UNSAT members (n = 5, 6, 9, 10, 13, 14), each with a v13-checked certificate |
| Declined | all 70 other sources, non-graceful ones in at most 6 ms each |
| Changed decisions | exactly 4: AK12's n = 9, 10, 13, 14, the union's misses (it already decided n = 5 and 6) |
| Wrong | 0 |

## Protocol (`experiments/claude_am5_parity_audit.py`, frozen before the run)

**Sources.** All are regenerated from their own modules and blinding seeds; every sha256 equals its manifest entry.

| Family | Problem | Sources |
|---|---|---|
| AK12 | graceful cycles | 12 |
| AH4 | Mycielski colouring | 8 |
| AI4 | van der Waerden | 12 |
| AJ4 | van der Waerden | 6 |
| AK4 | queens colouring | 8 |
| AL4 | Golomb rulers | 10 |
| AK11 | random-graph colourings | 20 |

**Union decision.** This is the one recorded by each panel's frozen v7k23 run on the same bytes: its `eval.jsonl`, with a v11 replay.

**Union + route.** The route's checked UNSAT where it fires (`AL10.timed`, one 10 s slice), and otherwise the union's decision. The route's decline time is reported as the cost the union would pay.

Load average was about 22.

## Results

Results are in `experiments/results/am5-parity-audit/` (`run.json`, `run.jsonl`).

| family | sources | route fired | changed decisions | max decline CPU |
|---|---|---|---|---|
| AK12 graceful cycles | 12 | 6 (n = 5, 6, 9, 10, 13, 14) | 4 (n = 9, 10, 13, 14) | ≤ 0.02 s on the six SAT members |
| AH4 Mycielski | 8 | 0 | 0 | ≤ 6 ms |
| AI4 + AJ4 van der Waerden | 18 | 0 | 0 | ≤ 6 ms |
| AK4 queens | 8 | 0 | 0 | ≤ 6 ms |
| AL4 Golomb | 10 | 0 | 0 | ≤ 6 ms |
| AK11 random graphs | 20 | 0 | 0 | ≤ 6 ms |

The non-graceful sources fail the route's first structural test: the widths do not show n clauses of width n + 1 together with 2n of width n.

## Conclusion

AM5 is **confirmed**. Added to the union, the graceful parity route changes exactly the four decisions the union missed (AK12, n = 9, 10, 13, 14), all with v13-checked refutations. It declines all 64 sources of the other six families in at most 6 ms each, with no wrong answer.
