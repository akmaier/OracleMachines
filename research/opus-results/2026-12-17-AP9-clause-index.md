# AP9 — clause-index mode makes AM8's 11 layout-failing sources expressible (v5's verdict on all 11); corpus coverage 1,391 / 1,397, speed unchanged

Task (todo.md AP9): AM8's 11 layout-failing sources. A tolerant line map (comments, blank lines and multi-line clauses
located by token offsets) should make them expressible, with v5's verdict on all 11 and unchanged speed on the large
certificates.

**Verdict: confirmed.**

- **The 11 sources.** With `index_mode: "clauses"`, all 11 layout-failing sources become expressible, and all 11 get v5's verdict (10 accept, 1 reject).
- **The whole corpus.** 1,391 of AJ9's 1,397 certificates are expressible, all 1,391 with v5's verdict. The remaining 6 name a clause the source does not contain.
- **Speed on the large certificates** is unchanged:

  | Certificate | Clause mode | Line mode | v5 |
  |---|---|---|---|
  | o5_64 | 1.64 s | 1.58 s | 3.57 s |
  | W6 02870 | 1.10 s | 1.12 s | 2.32 s |

## Change (`verifier/verify_capacity_lines.py`, optional field)

With `index_mode: "clauses"`, the numbers in `pigeon_lines` / `local_lines` name clauses as `verify_certificate.read_dimacs` reads the source:

- lines starting with c, p or % after stripping are skipped;
- a 0 token ends a clause, so clauses may span lines;
- a trailing clause without 0 is kept.

There is no layout condition in this mode. A named clause is a source clause as v4's reader reads it, so v4's membership test again reduces to "not a tautology". Overrides (AM8) and the slice-based canonical forms work unchanged.

**Producer** (`experiments/claude_ap9_clause_index.py`): source clauses are indexed by literal set as `read_dimacs` reads them, with overrides where the literal order differs.

## Results

Results are in `experiments/results/ap9-clause-index/` (`run.json`, `corpus.jsonl`). Load average was about 21–25.

| | count |
|---|---|
| corpus | 1,397 |
| expressible (clause mode) | **1,391**: AM8's 1,380 plus the 11 layout-failing ones |
| verdict equal to v5 | **1,391 / 1,391** |
| layout-failing sources: converted / equal / v5 accepts | 11 / 11 / 10 |
| not expressible | 6 (a local clause not in the source) |

## Conclusion

AP9 is **confirmed**. Naming clauses by their index in v1's reading of the source, instead of by physical line, removes the layout condition. Every corpus certificate whose clauses are source clauses becomes expressible, with v5's verdict and without losing the 2× speed on the large certificates.
