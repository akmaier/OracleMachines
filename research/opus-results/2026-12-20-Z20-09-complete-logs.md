# Z20-09 — on complete z3 logs the repair driver gives v21-accepted refutations for **39 of 57** C7 sources. 24 need no repair at all, and the rest need 1–18. The repair count does not grow with log size. All 8 that stall do so because z3 deleted clauses its later lemmas still use: without deletions all 8 logs replay as valid DRUP (v21's check, in-process). 10 logs differ from the source by z3's unit simplification and do not map

Task (todo.md Z20-09): does z3's log on 03117 (W20-04) repair like 03161's (3 repairs), and how does the repair count scale with log size across Y20-08's mapped sources? Report a table of repairs vs additions, and the v21 verdicts.

**Scope.** After Z20-10 found that Y20-08's driver had read the logs before z3 flushed them, this row re-ran the driver on the **57 complete logs**. 03117 (W20-04) is still running and is not included.

## Method

**Main run.** `experiments/claude_z20_09_complete_logs.py`, frozen before the run in `447fca587`. This is W20-04's post-z3 code unchanged:

- `iso()` mapping;
- v21 `check_drup` with the repair hook (V89 under ¬C, with lines p ∨ C inserted);
- tail closure;
- caps of 200 repairs / 2 h CPU;
- a fresh v21 check of the written certificate in a separate process.

The z3 call is replaced by reading the complete log Y20-08 left on disk. Logs run smallest first.

**Follow-up,** after the run, on the 8 stalled logs: `experiments/claude_z20_09_no_deletions.py` replays each mapped log through v21's `check_drup` in-process, once with and once without z3's deletion steps.

## Results (57 sources)

| Outcome | Sources |
|---|---|
| mapped, repaired / closed, **v21 ACCEPT** (separate process) | **39** |
| mapped, stalled ("lemma not RUP, unrepaired": V89 finds the present clauses ∧ ¬C satisfiable) | 8 |
| not mapped: z3's input differs from the source by top-level-unit simplification (counts differ by 2–491) or, for 02682, has equal counts but no exact map | 10 |

**Repairs per accepted source.**

| Repairs | 0 | 1 | 2 | 3 | 4 | 5 | 10 | 18 |
|---|---|---|---|---|---|---|---|---|
| Sources | **24** | 2 | 5 | 2 | 2 | 2 | 1 | 1 |

These logs are short: 2–69 additions. The 18-repair source has 69 additions, and v21 accepts every certificate within 0.6 s.

With Y20-08's 16 (1 to 536,035 additions, 1–2 repairs each, one 16) and 03161 (88,596 additions, 3 repairs), there is still no trend with log size: the repair count stays at 0–3 for most sources, with occasional outliers (16, 18).

**Stalls are deletions, not missing reasoning.**

| Source | Additions | Deletions | v21 replay with deletions | without deletions |
|---|---|---|---|---|
| 02006 | 8 | 1 | lemma [-12] not RUP | **valid** |
| 02005 | 8 | 7 | lemma [-245] not RUP | **valid** |
| 01897 | 15 | 15 | lemma [285] not RUP | **valid** |
| 01564 | 22 | 27 | lemma [-15, -14] not RUP | **valid** |
| 00702 | 5 | 4 | lemma [-849] not RUP | **valid** |
| 00774 | 4 | 76 | lemma [608] not RUP | **valid** |
| 00288 | 4 | 116 | lemma [-475] not RUP | **valid** |
| 01447 | 6 | 4 | empty clause not RUP | **valid** |

z3's logs delete clauses that later lemmas depend on, for example reason clauses of its in-processing. After those deletions the lemma is not implied by what is left, so the implication-based repair correctly finds nothing to insert. Dropping the deletions, which is always sound for DRUP, makes all 8 logs valid as they stand. These deletion-free replays are in-process `check_drup` results; no certificate file was written or rechecked in a separate process.

**Reading.**

- Once read completely, z3's logs are mostly valid DRUP already: 24 of 39 accepted with no repair. Earlier "repairs" (Y20-08) were largely the tail of truncated reads.
- Two log artefacts remain:
  - deletions of still-needed clauses, fixed by ignoring deletions;
  - a logged input that is the unit-simplified source, which needs a mapping up to top-level units (10 sources).

**Answer.** The repair count does not scale with log size: 0–3 for almost all sources, with outliers of 10, 16 and 18. On complete logs the driver plus a deletion-free fallback would certify **47 of 57** C7 sources from z3's own reasoning: 39 v21-accepted certificates, plus 8 that replay valid without deletions. The remaining 10 need unit-aware mapping. 03117 (W20-04) is still running and will be added to W20-04's row.

Results: `experiments/results/z20-09-complete-logs/run.json`. The deletion-free table is reproduced here from the follow-up's output.
