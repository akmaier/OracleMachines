# AM3 — Golomb m = 9, L = 44 (AL4's SAT miss): the optimal ruler is found in 3,021 search nodes (0.03 s) and checked on the blinded source

Task (todo.md AM3): AL4's SAT miss (m = 9, L = 44) gets a checked model within 60 s from a branch-and-bound ruler search
with distinct-difference pruning, checked on the blinded source.

**Verdict: confirmed.**

- **Ruler:** {0, 1, 5, 12, 25, 27, 35, 41, 44}, with 36 distinct differences.
- **Search:** 3,021 nodes in 0.026 s.
- **Model:** written over AL4's full encoding, it satisfies every canonical clause and every clause of AL4's blinded source `94ce86375015db6c` (sha256 = manifest).
- **Total:** 0.16 s. The union timed out at 10 s on this source.

## Method (`experiments/claude_am3_golomb_sat.py`)

**Search.** Marks are placed in increasing order, with 0 first and L last.

- A candidate a is skipped if a difference a − b to an earlier mark b, or the closing difference L − a, is already used.
- The first complete ruler is returned.

**Model.** The ruler is written in `golomb()`'s variable allocation:

| Variables | Value |
|---|---|
| marks x_p | p is in the ruler |
| counter registers s(p, j) | at least j marks among 0..p |
| difference variables z(p, d) | x_p ∧ x_(p+d) |

The model is evaluated on every canonical clause, then mapped through `AC17.blind`'s signed permutation (reproduced from AL4's seed) and evaluated on every blinded clause.

## Result

Results are in `experiments/results/am3-golomb-sat/run.json`. Load average was about 22–24.

| ruler | differences | nodes | search | model on canonical / blinded clauses | total |
|---|---|---|---|---|---|
| 0 1 5 12 25 27 35 41 44 | 36 distinct | 3,021 | 0.026 s | ok / ok | 0.16 s |

## Conclusion

AM3 is **confirmed**. A plain distinct-difference branch and bound finds the 9-mark optimal Golomb ruler in 0.03 s and yields a model accepted on AL4's blinded source, where the frozen union's generic routes timed out at 10 s.

The UNSAT side (AL4's m = 8, L = 33 miss) is a different matter: it needs the search to be exhausted with a certificate (AM2).
