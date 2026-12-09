# V88: dispatch-wide negative control under random signed renaming

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V88.

* **Code:** [`experiments/claude_v88_signed_dispatch.py`](../../experiments/claude_v88_signed_dispatch.py).
* **Output:** [`run.json`](../../experiments/results/claude-v88-signed-dispatch/run.json).
* **Replay:** `python3 -m experiments.claude_v88_signed_dispatch`, about
  3 h.

## Setup

Every structured panel among V67's frozen inputs gets a **random signed
renaming**: each variable is flipped with probability 1/2, seeded per input.
That is 1,074 inputs from 15 groups. Satisfiability, and therefore the
truth, is unchanged. V67's dispatch runs on the renamed copies and is
compared with V67's run on the originals.

## Results (10 CPU s each; 0 wrong)

**116 decisions lost, 1 gained.**

| group | before | after | | group | before | after |
|---|---|---|---|---|---|---|
| v3 PHP | 232 | 232 | | v52 Hall panel | 26 | 23 |
| v8 | 77 | 77 | | v57 | 54 | 54 |
| v31 colourings | 96 | 96 | | v58 | 24 | 24 |
| v43 zoo | 44 | 42 | | v61 capacity, subsets | 36 | 27 |
| v45 encodings | 33 | 33 | | **v62 encoded capacity** | **87** | **48** |
| v46 mutilated / PHP | 34 | 25 | | v69 timetabling | 72 | 61 |
| v47 Tseitin | 18 | 18 | | **v72 held-out encodings** | **81** | **39** |
| | | | | v74 scheduling | 72 | 72 |

**Decisions by step:**

| step | before | after | sign-invariant? |
|---|---|---|---|
| capacity Hall | 165 | **1** | no: pigeons are the all-positive clauses, holes need all-negative clauses or positively defined registers (V73) |
| positive counting | 82 | **1** | no: as V44 found |
| Hall, colouring and shaped | 62 | **1** | no: candidates and exclusions are recognized by sign |
| Hall, overlap | 24 | 15 | partly |
| GF(2) | 61 | 61 | **yes**: parity is sign-invariant |
| literal counting | 35 | **122** | **yes**: it takes over most counting and Hall instances |
| CDCL, UNSAT | 237 | 365 | yes, but limited by speed |
| CDCL, SAT | 320 | 305 | 15 large SAT instances lost (V62 6, V72 7) |

## Findings

* **Polarity is a premise of most of the certificate searches,** not only
  of capacity (V73) and counting (V44). GF(2) and literal counting are the
  exceptions.
* **CDCL and literal counting absorb most of the loss.** On PHP, V31, V45,
  V57, V58 and V74 the dispatch still decides everything. The losses
  concentrate where only capacity certificates work:
  * capacity families: V62 −39, V72 −42, V69 −11, V61 −9;
  * mutilated chessboards: V46 −9, where Hall alone scales.
* **SAT instances lose too.** CDCL's default phase sets every variable
  false first, which suits matching-shaped SAT instances; a renaming
  removes that advantage, and 15 large SAT instances are lost.
* **Soundness is unaffected,** with 0 wrong answers. The searches depend on
  polarity; the checkers do not.

## Consequence

Signed invariance of the certificate searches is now the largest
robustness gap measured. **V77 is re-opened with higher priority.**

1. Make holes and pigeons literal-level throughout, as V45 did for
   counting and V64's verifier already supports.
2. Orient variables structurally before the search. Two candidates:
   orient each variable by the sign under which it occurs in the
   exclusion-type clauses, or use a sign-invariant matching criterion.
3. A cheap check is to re-run V88 on each change.
