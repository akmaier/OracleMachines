# AE12 (claim falsified): A shared per-source index that skips AC16's membership tests on failed necessary conditions saves only 3.0 % of W6's total membership CPU (265.6 → 257.7 s), with no cell change. The skipped tests were already cheap on the sources they skip, the index itself costs 25 s, and the expensive capacity test (C6, 126 s) has no valid cheap precondition. A first version, which wrongly required positive pigeon clauses for C6, changed 2 cells and was corrected

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AE12.

## Method (`experiments/claude_ae12_shared_index.py`, base `0745d5fa2`)

**Shared index**, one pass over each source's parsed clauses: number of unit clauses, binary clauses and all-positive clauses; the longest width; and whether the positive clauses are variable-disjoint.

**Necessary conditions** for each test's acceptance, taken from its definition and asserted on every source the test accepted in AC16:

| test | condition |
|---|---|
| C1 table guard, C2 adder guard, C5 AC4 rule | ≥ 1 unit clause (the x_0 units) |
| C3 ordering | ≥ 1 binary clause |
| C4 blind adder | ≥ 1 unit and ≥ 1 binary clause |
| C6 capacity | **none** (see the correction below) |

**Replay.** A test whose condition fails is skipped. Each source pays the index cost once, plus AC16's measured CPU for the tests it still runs, in AC16's order up to the first acceptance. The index cost is measured here on all 3,576 sources, at host load ≈ 20.

**Results file:** `run.json` `0a253293…`.

## Result

| | AC16 order, no index | with shared index |
|---|---|---|
| total membership CPU | 265.6 s | **257.7 s** (index 25.3 s included) |
| saving | — | **3.0 %** |
| changed cells | — | **0** |
| necessary-condition violations | — | 0 |
| tests skipped | — | C1: 3,029, C2: 3,029, C3: 1,005, C4: 3,018, C5: 3,014, C6: 0 |

**Correction during the run.** The first version required ≥ 2 all-positive clauses for C6. It changed 2 cells (w6:00637 and w6:00638 are C6 members with 1 and 0 positive clauses), because X60 / W84 orient the pigeon family's signs themselves. With C6 never skipped, cells are unchanged by construction, and the saving fell from 5.2 % to 3.0 %.

## Reading

* **The ≥ 30 % claim fails by an order of magnitude.**
  * The guards C1, C2, C4 and C5 are skipped on about 85 % of sources, but there they already decline in sub-millisecond time.
  * The index pass (25 s) costs about as much as the skipped work.
  * C6 holds about half of all membership CPU (126 s) and admits no sound cheap precondition.
* **With AD12's result, this closes the "cheaper membership by organisation" line.** Neither ordering nor shared prefilters move total membership cost by more than ~12 %. The cost is in X60's hole construction and C5's probing, so cutting it means making those two algorithms cheaper.

## Files

* Code: `experiments/claude_ae12_shared_index.py`
* Results: `experiments/results/ae12-shared-index/run.json`
