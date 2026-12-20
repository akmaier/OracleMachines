# D20-13 — cross-check of the December 19 / 20 results against todo.md: 0 broken paths and 0 unreferenced December 19–20 docs. 214 rows were touched on those days, 196 of them are still awaiting review, and none lacks a document. Two stale In-progress rows (AO6, AQ12; their run finished December 17) are now closed. Three In-progress rows are legitimately running, and X32 is a documented stop

Task (todo.md D20-13): cross-check the December 19 and 20 result index against the queue. List completed rows without notes, broken paths, stale in-progress entries and unreviewed results. Link fixes by task ID, and do not mark anything accepted on behalf of the reviewer.

## Method (a read-only scan, run at about 14:15 on December 20)

**Rows.** Every todo.md task row. A row counts as a December 19 / 20 row when its status cell names one of those dates in an "In progress", "Ready for review", "Corrected", "Receipts checked", "Partial review" or "Reviewed" status.

**Paths checked.**

- every backticked `research/opus-results/…` path and every markdown link `](…)` in todo.md rows;
- every markdown link and backticked `experiments/…`, `verifier/…` or `research/…` path inside the 2026-12-19-* and 2026-12-20-* docs.

**Docs.** Each December 19–20 doc must be referenced from todo.md.

**Running jobs.** For every In-progress row, whether its process is running (`pgrep`).

## Findings

| Check | Result |
|---|---|
| December 19 / 20 rows | **214** (196 "Ready for review", 14 already reviewed by Codex: "Corrected", "Receipts checked", "Partial review", "Reviewed 2026-12-19/20") |
| Completed (Ready for review) December 19 / 20 rows without a doc or note | **0** |
| Broken paths in rows | **0** |
| Broken paths in December 19–20 docs | **0** (one false positive: `experiments/claude_t19_04_v7k30.py:34–42` in V20-14, a file-and-line reference to an existing file) |
| December 19–20 docs not referenced by any row | **0** |
| Unreviewed results | 196 December 19 / 20 rows in "Ready for review", left as they are (not marked accepted) |

**In-progress rows.**

| Row | Since | Process | Classification / fix |
|---|---|---|---|
| **AO6** | 2026-12-17 | not running | **stale.** The run finished December 17 at 11:17 (`ao6-fast-hints-lifts/run.json`, untracked). **Fixed:** closed as Ready for review with `2026-12-20-AO6-AQ12-fast-hints.md` (commit `1c899d760`). |
| **AQ12** | 2026-12-17 | (AO6's run) | **stale.** Same run. **Fixed:** closed with the same doc and commit. |
| W20-04 / W20-05 | 2026-12-20 | **running** | active: the repair driver on 03117. W20-05's question was answered by 03161 (v21 ACCEPT, in W20-04's run.json), and the doc waits for 03117. |
| U19-20 | 2026-12-19 | **running** | active: K8 five-label build finished (3,360 cases, 1,928,303 lines, build 2,297 s); the hinted check is running. |
| AT4 | 2026-12-19 | **running** | active: Kakuro generation / evaluation. |
| X32 | 2026-12-11 | not running | documented stop ("run stopped by Claude Code under system memory pressure … not restarted"). Not stale in the sense of an unreported result; left as recorded. |

**Fixes made (by task ID).** AO6 and AQ12 are closed from the run's record. Nothing else was changed, and no row was marked accepted.

Data: this doc (the scan is reproducible from todo.md and the docs as of commit `1c899d760`).
