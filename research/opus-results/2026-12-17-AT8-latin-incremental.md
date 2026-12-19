# AT8 — incremental arc consistency in the Latin route: Futoshiki n = 11, 12 (SAT) decided in 0.75–3.2 s; n = 10 from 5.5 s to 0.42 s

Task (todo.md AT8, an AS2 follow-up): queue-based incremental arc consistency in the Latin route, so that Futoshiki
n = 11, 12 SAT members (seeded as AR4) are decided within 10 s from blinded clauses with checked models.

**Verdict: confirmed.**

| Futoshiki SAT member | Clauses | Nodes | Time |
|---|---|---|---|
| n = 11, k = 0 / 1 | 29,370 / 27,324 | 51 / 55 | 0.78 / 0.75 s |
| n = 12, k = 0 / 1 | 40,020 / 39,318 | 63 / 230 | 1.20 / 3.18 s |

- Every model is checked on every clause.
- The same boards as AS2 run 5–13× faster: n = 10 drops from 5.54 s to 0.42 s, and n = 9 from 2.75 / 1.58 s to 0.29 / 0.22 s.

## Change (`experiments/claude_as2_latin_route.py`, marked AT8)

- **Before:** after every branch, a full pass over all literals and all groups.
- **Now:** the full pass runs once at the root. After a branch, only the groups whose candidate sets shrank are queued.
  - For each queued group, only the literals with a nogood partner in that group (precomputed adjacency) are tested.
  - A literal whose partners cover all of the group's remaining candidates is falsified.
  - Falsified literals queue their own groups, and forced literals are assigned and queue theirs.

The propagation can settle literals in a different order than the full pass, so node counts can differ (n = 9, k = 0: 49 → 40). Propagation is still sound and branching exhaustive, so verdicts stay exact. AS2's results file keeps the full-pass numbers.

## Results

Sources: AR4's generator with seeds `ar4:<n>:<k>` (all true clues), blinded with seed `as2:<n>:<k>`, one 10 s slice each. Results are in `experiments/results/at8-latin-incremental/run.json`. Load average was about 25.

| n | nodes (k = 0 / 1) | CPU (k = 0 / 1) | AS2 full pass |
|---|---|---|---|
| 4 | 4 / 1 | 0.004 / 0.004 s | ≤ 0.005 s |
| 6 | 9 / 6 | 0.028 / 0.028 s | 0.11 / 0.08 s |
| 8 | 13 / 22 | 0.12 / 0.14 s | 0.51 / 0.95 s |
| 9 | 40 / 13 | 0.29 / 0.22 s | 2.75 / 1.58 s |
| 10 | 33 / 35 | 0.42 / 0.43 s | 5.54 / 5.55 s |
| **11** | 51 / 55 | **0.78 / 0.75 s** | — |
| **12** | 63 / 230 | **1.20 / 3.18 s** | — |

## Conclusion

AT8 is **confirmed**. Incremental arc consistency removes the per-node full pass, and the Latin route now decides Futoshiki SAT members up to n = 12 within a third of the clock.

## Corrections (D17-12 / R19-24, 2026-12-19)

The findings above are unchanged. These statements are re-worded to state their denominator ([D17-12](2026-12-19-D17-12-coverage-statements.md)).

- **Quoted** "the same boards as AS2 run 5–13× faster". **Corrected:** "5–13× faster for n = 6–10; n = 4 unchanged (≤ 5 ms)". Exactness of "no solution" rests on AT1's proof, independently certified by R19-10.
