# AK7 — AI8's lifting from other base graphs: all 12 refutations check; 9 fit in 10 s, the three largest j = 3 need 10.4–16.3 s

Task (todo.md AK7): AI8's lifting is not specific to Mycielski graphs from K₂. For μ^j(G) with G in {C7, C9, K4,
Petersen} and j = 1–3, refuting χ − 1 colours by lifting a RUP refutation of G is checked by v13 within 10 s.

**Verdict: confirmed for the argument, partly for the clock.**

- All 12 lifted certificates are accepted by v13.
- 9 of 12 are built and checked within one 10 s CPU slice.
- The three largest (μ³ of C9, K4 and Petersen; 79, 39 and 87 vertices) take 10.4, 13.6 and 16.3 s uncapped.

## Construction (`experiments/claude_ak7_general_lift.py`)

- **μ(G)** is built exactly as AH4 builds it: copy, shadows adjacent to the copy neighbours, and an apex adjacent to all shadows. Then χ(μ^j(G)) = χ(G) + j.
- **Base refutation:** V89 CDCL on AH4's colouring of G with χ(G) − 1 colours. Its proof is checked on its own by `check_rup`.

  | base | χ | base colours | base proof |
  |---|---|---|---|
  | C7, C9 | 3 | 2 | 2 lines |
  | Petersen | 3 | 2 | 2 lines |
  | K4 | 4 | 3 | 7 lines |

- **Lifting:** AI8's levels, unchanged (per apex colour: p / y definitions, ALO / AMO / edge lemmas, recursion, closure). At the bottom, the base proof's lines are emitted with every base literal x(v, a) replaced by the level's literal X[(v, K[a])] and the accumulated guard appended.
- **Why the base lines stay RUP:** G's colouring clauses over X are present there as guarded lemma lines. With the guard false, propagation on them equals propagation on G's own clauses after renaming. Extra clauses only strengthen unit propagation, as in AK1.
- **Clock:** build + v13 check in one 10 s CPU slice, base proof included. Instances over the clock were re-run uncapped.

## Results

Results are in `experiments/results/ak7-general-lift/` (`run.json`, `run.jsonl`). Load average was about 23–25.

| base | j | vertices | edges | colours | clauses | defs | lines | v13 | CPU |
|---|---|---|---|---|---|---|---|---|---|
| C7 | 1 | 15 | 28 | 3 | 144 | 84 | 217 | ok | 0.02 s |
| C7 | 2 | 31 | 99 | 4 | 613 | 696 | 2,477 | ok | 0.32 s |
| C7 | 3 | 63 | 328 | 5 | 2,333 | 4,720 | 21,271 | ok | 7.26 s |
| C9 | 1 | 19 | 36 | 3 | 184 | 108 | 277 | ok | 0.03 s |
| C9 | 2 | 39 | 127 | 4 | 781 | 888 | 3,165 | ok | 0.55 s |
| C9 | 3 | 79 | 420 | 5 | 2,969 | 6,000 | 27,151 | ok | **10.45 s** (over the clock) |
| K4 | 1 | 9 | 22 | 4 | 151 | 96 | 405 | ok | 0.02 s |
| K4 | 2 | 19 | 75 | 5 | 584 | 840 | 4,201 | ok | 0.74 s |
| K4 | 3 | 39 | 244 | 6 | 2,088 | 6,180 | 35,491 | ok | **13.58 s** (over the clock) |
| Petersen | 1 | 21 | 55 | 3 | 249 | 120 | 397 | ok | 0.04 s |
| Petersen | 2 | 43 | 186 | 4 | 1,045 | 984 | 4,409 | ok | 0.87 s |
| Petersen | 3 | 87 | 601 | 5 | 3,962 | 6,640 | 37,291 | ok | **16.29 s** (over the clock) |

**What the cost depends on.**

- **Colours more than vertices.** Of two graphs, the one with more colours (K4 μ³: 39 vertices, 6 colours) costs more per vertex than C9 μ³ (79 vertices, 5 colours).
- **Not the base proof.** It is 2–7 lines in every case.
- **The check dominates.** The check of 21–37k lines is the whole cost, as for AI8 (M6: 16k lines in 3 s; M7: 126k lines in 52 s) at load about 24.

## Conclusion

AK7 is **confirmed for the argument**: the lifting works from any base with a RUP refutation, and all 12 μ^j(G) certificates check.

**The 10 s clock holds through j = 2 for every base, and at j = 3 only for C7.** The three larger j = 3 instances need 10.4–16.3 s, almost all of it in the v13 check. The lever for the clock is again the checker (AK9).
