# K26-03 — Bind each change to its source

Task (todo.md K26-03): after K26-01, map each table, key and field to a specific archived observation or summary and check its explanation. Recount each field and source by name. Reject the two preserved-total edits, wrong types and repeated or missing records. Accept equivalent ordering.

**Module.** [`experiments/claude_k26_03_change_sources.py`](../../experiments/claude_k26_03_change_sources.py) (`958db1e7…`), base `0dd64842a`. It imports J26-06, K26-01, I26-01, I26-04 and J26-04 (the strict JSON loader) unchanged, each pinned by sha256. It also pins the I26-07 `coverage.csv` and `changes.csv` and the two K26-01 companion files. It runs in about 1.5 s, and two runs gave byte-identical outputs.

**Outputs** in [`experiments/results/k26-03-change-sources/`](../../experiments/results/k26-03-change-sources/):

| File | sha256 | Content |
|---|---|---|
| `bindings.csv` | `6b35e3c6…` | one row per change: binding kind, what it is bound to, the facts read there, and the expected explanation |
| `recount.json` | `20ab46f0…` | counts of the 23 records by binding kind, by field and by source |
| `controls.json` | `680d290f…` | the 22 cases below with their findings |

## The 23 bindings

The reference starts from the 23 actual differences that J26-06 finds between the frozen H26 tables and the I26 records. Each difference is bound to the records it rests on, and the facts are read there. The expected explanation is generated from those facts, so every number in an explanation is a recount, not a copy. Each binding also asserts that its old-to-new step matches the facts (for example, +81 rows, +21 failed rows, +1 pair, −1 not observed).

| Records | Bound to | Facts read | Explanation |
|---|---|---|---|
| 6 × coverage `comparison_observation` (02401, 02583, 02807, 02871, 02895, 02903) | the named comparator row, e.g. `r19-02-low-load/runs.jsonl line 2 $` | the row's ID, arm and `timeout` match the frozen text, and the printed clock (`cpu` or `worker_cpu`) is 10.0 | `I26-04/I26-05: a timeout clock is a placeholder` |
| 2 × coverage `comparison_observation` (4779d39e…, abd18d3c…) | the fields `r19_08` and `t19_24` copied into the selected row `k20-21-r1908-fresh/run.json $.rows[2]` / `[0]` | both copied fields equal the frozen JSON, and at least one is `timeout 10.0` | the same |
| d9748eb3 `timing_missing`, `comparison_observation` | the 9 positions of d9748eb3, all in `k20-22-replay-cpu/run.json` `r1901.rows` | 9 timeouts, 0 deadlines (also checked inside the corrected text) | `I26-01/I26-03: K20-22 r1901 rows` |
| 2 × coverage.json `outside_by_missing_condition` | the I26-07 `timing_missing` recount | exactly one original moved, d9748eb3 (UNSAT), from "no timing row" to "did not finish" | `I26-03: d9748eb30378b8eb has nine r1901 timeouts` |
| H26-05 `matched` column and its label | I26-02 relation counts | 246 selected-file and 252 verified positions, both in the corrected text | the two reviewed I26-02 texts |
| union `rows.total` | census sections H26-04 did not read | r1901.rows 9, T19-15 72 | `I26-01: two sections not read (K20-22 r1901 9, T19-15 72)` |
| union `rows.by_class.failed` | unfinished rows in those sections, all timeouts | 9 r1901, 12 T19-15 | `I26-01: + 9 r1901 timeouts + 12 T19-15 timeouts` |
| union `rows.by_class (fit outside the 312)` | the 60 fit positions not on a checked original | all in T19-15 (`t19-15-23/run.json`), all 60 digests in the AS9 manifest | `I26-01/I26-03: T19-15, AS9 inputs outside the 312` |
| union `rows.by_reason.failed: timeout` | timeouts in the unread sections | 9 r1901 + 12 T19-15 | K26-01's generated text |
| union `log_originals` ×2, `not_observed` ×2, `observed_detail` | the 9 r1901 positions of d9748eb3 | 9 timeouts and no row among the 399 rows H26-04 read | K26-01's generated texts |

In total, 16 records are bound to observations and 7 to summaries. Recounted by name from the bindings, the fields and sources equal the K26-01 manifest's `by_field` and `by_source` exactly.

## The check

`check(d, ref)` reads `changes.csv` and `tables.json` in a table directory. It reports five kinds of finding:

| Kind | What it checks |
|---|---|
| records | the header (as a set of column names), the field count of each line, and repeated, missing and surplus (table, key, field) records |
| values | the frozen and corrected values against the records |
| explanation | the source text against the explanation bound to that record |
| types | `changes` has exactly `total`, `by_field` and `by_source`; `total` and every count are JSON integers (not booleans, strings or floats); both maps are objects |
| counts | `total`, and every name and every count in `by_field` and `by_source`, recounted from the records |

Rows, columns and JSON keys may appear in any order.

## Cases

Cases run on temporary copies of the K26-01 companion (the I26-07 data CSVs plus the two companion files), unless the case says otherwise. Where records change, the summary is rebuilt, so only the targeted kind can fire.

| Case | Findings |
|---|---|
| K26-01 companion | none |
| records reversed; columns reversed; `by_field` and `by_source` keys reversed | none |
| I26-07 legacy log (17 records) | records 6 (the six missing H26-04 entries) |
| **afternoon: shift one count between fields** | **counts 2** |
| **afternoon: swap two source explanations** (first and last) | **explanation 2** |
| swap the explanations of two H26-04 records | explanation 2 |
| shift one count between sources | counts 2 |
| rename a field in `by_field` (`rows.total` → `rows.totl`) | counts 2 |
| `total` as `"23"`; `total` as `23.0`; a `by_field` count `true`; a `by_source` count `"8"`; `by_field` as a list | types 1 each |
| a record repeated; a record dropped; an invented record | records 1 each |
| a ragged record (it is then also missing) | records 2 |
| one recount changed inside an explanation (12 → 13 T19-15) | explanation 1 |
| afternoon-style completion: one generic explanation for the six added entries | explanation 6 |
| afternoon: replace one corrected value (480 → 481) | values 1 |

Both preserved-total edits from the afternoon review are rejected. The review's own completion copy used one generic text, "J26-06 reconciliation of r1901 and T19-15", for all six added entries. That copy has the right values, but its explanations are not bound to the specific records, so this check rejects it. The K26-01 companion passes.

## Limits

- **Explanations must match exactly.** They are generated from the records, so a paraphrase is reported as a different explanation, even if it is accurate.
- **The bindings cover exactly these 23 differences.** A new correction to the frozen tables needs a new binding rule.
- **This is a module, not yet a reader.** K26-06 is to integrate it with the file-list check (K26-02) and the J26-07 stages, and report the legacy 17-entry log separately from the complete 23-entry log.

Reproduce from the repository root with Git history available:

```sh
python3 -B -m experiments.claude_k26_03_change_sources
```
