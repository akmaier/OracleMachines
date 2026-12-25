# F25-08 — One corrected companion and a short guide

Task (todo.md F25-08): after F25-01 through F25-04, link their outputs by position and source digest. Verify all totals and role counts against the raw logs. Provide one read-only validation command and test it on a copy with one incorrect summary cell. Leave the E25 files reproducible.

Script: [`experiments/claude_f25_08_companion.py`](../../experiments/claude_f25_08_companion.py), base `15cb88580`. It runs in about 2 s, including three runs of the validation command. Two serial runs gave byte-identical outputs. F25-02, F25-03 and F25-04's modules are imported unchanged; their sha256 is pinned.

**Outputs**, in `experiments/results/f25-08-companion/`:

| File | sha256 | Holds |
|---|---|---|
| [`companion.csv`](../../experiments/results/f25-08-companion/companion.csv) | `1f4c2073…` | the corrected companion: one row per chosen call (215), keyed by `position` and `source` |
| [`summary.json`](../../experiments/results/f25-08-companion/summary.json) | `5569b70e…` | counts of every class column, and printed-decimal sums of the timing columns |
| [`check.json`](../../experiments/results/f25-08-companion/check.json) | `b1922cb0…` | pins, the validation command's result on the outputs and on the two copies |

## Guide: reading a row

Each row is one chosen call. It is identified by its log position (`<log> line N $` or `<log> $.<rows>[i]`) and its source cnf digest.

| Columns | Meaning | From |
|---|---|---|
| `id`, `verdict`, `match`, `match_run`, `match_tag` | the original, its verdict, and the matched call's E25-05 class, run and tag (the tag is rebuilt from the row's own fields) | log row, E25-05 |
| `pooled`, `exit_recorded` | the clock class (199 pooled K20-22 readings, 16 serial), and whether the row records an exit (none) | E25-05 / C25-05, log row |
| `receipt_run`, `receipt_call`, `receipt_path`, `receipt_is_match` | the selected receipt in the Dec 23 noon `replay.json`, and whether it is the matched call (213 yes; 02582 and 02830 have the same tag in another run) | F25-04 |
| `verified_record` | the retained record of the matched call (`$.verified[i]`) | F25-04 |
| `clock_field`, `clock_value`, `checker_value` | the clock as C25-05 reads it (`cpu`, or `worker_cpu` for D17-02, S19-02, K20-20) and `checker_cpu`, as printed | F25-02 |
| `total_field`, `total_value`, `component_sum` | the source's own total field (`total_cpu` 9, `total` 203, none 3), its printed value, and clock + checker | F25-02 |
| `logged_fields` | which full digests the row itself logs: `top_input=$.sha256` (3), `witness=$.witness_sha256` (4) or `none` (208) | F25-01 |
| `roles_needed`, `input`, `witness`, `proof`, `evidence` | the roles the set needs, how each is fixed (`logged`, `via witness`, `later only`), and the call's evidence class | F25-03 |

**Two rules for reading it:**

- **Time stays with its own row.** For 02582 and 02830 the time is the S19-02 call's, not the D17-02 receipt's.
- **A total is printed only where the source printed one.** `component_sum` is the sum of the printed readings and is never a total for the three components-only calls.

## Validation command

Run from the repository root:

```sh
python3 -m experiments.claude_f25_08_companion --check            # this task's outputs
python3 -m experiments.claude_f25_08_companion --check <dir>      # a copy holding companion.csv and summary.json
```

The command compares parsed values and leaves the submitted output files unchanged. Use `python3 -B` to suppress Python bytecode cache writes. A successful comparison prints `OK` and exits 0. An ordinary value mismatch prints the differing cell and exits 1.

**Validation limit found in review.** On disposable copies the checker accepted a repeated `total_value` header with conflicting entries, a surplus field in row 02582, a duplicate JSON key and an extra key with a null value. A parser can discard a value before comparison. The [midnight review](2026-12-26-midnight-review.md) checked unique keys, unique headers and exact row widths separately on the submitted files. Use the reviewed file digests above to confirm the copies. G26-01 covers the checker correction.

**What it recomputes**, without reading any F25 output:

- **Logs.** Every row, from the eight raw logs, each asserted equal to its D25-02 history revision. Numbers are read as printed decimals.
- **Archive records.** The C25-07 manifest, the Dec 23 noon receipts, the Dec 23 evening verified records and four K20-21 files identified by the log. Two are models and two are certificates with separate proof files.
- **The summary**, from the recomputed rows.

It then compares the result with the given `companion.csv` and `summary.json`, cell by cell.

| Run | Exit | Output |
|---|---:|---|
| On the outputs | 0 | `OK` |
| Copy with one incorrect summary cell (`total_field.total` 203 → 204) | 1 | `summary summary.total_field.total: 204, recomputed 203` |
| Copy with one incorrect row cell (02582 `total_value` 8.317 → 12.156, its D17-02 receipt time) | 1 | `row 02582 cell total_value: '12.156', recomputed '8.317'` |

The copies were disposable, and the outputs were byte-identical before and after.

## Links between F25-01 to F25-04

For every row, the build asserts that the four F25 outputs agree with the recomputation. Each is joined by position, and by source digest where it has one:

| Output | Joined on | Cells compared |
|---|---|---|
| F25-01 `digest_columns.csv` | position | which digest fields are logged |
| F25-02 `companion_totals.csv` | match position, source | pooled flag, clock / checker / total fields and values, component sum, match class, run and tag |
| F25-03 `call_evidence.csv` | position, cnf digest | input, witness and proof status, evidence class, exit, chosen |
| F25-04 `receipt_links.csv` | match position, source | receipt run, call and path, verified record, receipt equals match |

All four agree for all 215 rows.

## Totals and role counts

All of these are recomputed from the raw logs and records. They are asserted and stored in `summary.json`.

| | Value |
|---|---|
| Rows / originals | 215 / 215 (123 SAT, 92 UNSAT) |
| Match class | 213 exact, 2 equal bytes in another run |
| Clock class | 199 pooled, 16 serial; no exit recorded |
| Total field | `total_cpu` 9, `total` 203, components only 3 |
| Roles needed | cnf + model 123, cnf + certificate 40, cnf + certificate + rup 52 |
| Input / witness / proof | input logged 3, via witness 4, later only 208; witness logged 4, later only 211; proof later only 52, none required 163 |
| Evidence | complete in log 2, witness logged with external proof later 2, input only 3, none 208 |

**Sums of the printed readings.** These are historical readings, summed as printed:

- clock 580.554 s and checker 60.981 s, for a component sum of 641.535 s;
- of that, 523.505 s pooled and 118.030 s serial;
- the 212 logged totals sum to 624.804 s.

## E25 files

The E25 files are only read. E25-05's and E25-06's outputs are pinned by the module.

The E25-08 guide's command block was rerun in a detached `git worktree` of `15cb88580`. The block exited 0, its `git status` printed nothing, and the worktree showed no tracked change, so all seven E25 output directories regenerated byte for byte. The worktree was then removed.

## Limits

- **Historical timings.** Pooled K20-22 checker readings remain pooled.
- **External proofs.** The 52 proofs are identified only by later records (F25-03).
- **Scope.** This command checks table values using existing records. It does not rerun producers, solvers or answer verifiers.

Reproduce from the repository root: `python3 -m experiments.claude_f25_08_companion`. Validate: `python3 -m experiments.claude_f25_08_companion --check`.
