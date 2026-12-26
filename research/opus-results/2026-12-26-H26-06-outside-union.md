# H26-06 — The 97 checked originals outside the timed union

**[08:00 review](2026-12-26-morning-review.md).** One row in the frozen table needs correction. The UNSAT input `d9748eb30378b8eb` has nine timeouts in the omitted r1901 section. The 97 exclusions comprise 92 unobserved, one with timeouts only and four with completed calls over budget.

Task (todo.md H26-06): give one row per digest with its verdict, evidence reference and the exact missing timing condition, using the earlier audits. Allow overlapping reasons and show their union. Reconcile 46 SAT and 51 UNSAT. Check whether any of the 22 unchecked X251 cases overlap by digest. Keep missing or unavailable comparisons explicit.

**Module and base.** [`experiments/claude_h26_06_outside_union.py`](../../experiments/claude_h26_06_outside_union.py) (`e995e16b…`), base `846c3e260`. It runs in about 1 s, and two runs gave byte-identical outputs.

**Inputs**, each pinned by full sha256:

- U24-08 `archive_table.csv` (`672d55a9…`): verdict, evidence class and record, U24-03 digest location, timeout-only flag;
- H26-04's `log_originals.csv` (`56141114…`);
- P24-08 `unknowns.json` (`7f7d7722…`): the 41 X251 misses and their categories;
- the eight timing logs, re-read with F25-02's parser (imported unchanged) to recover the printed values of the not-qualifying rows. The re-read rows equal H26-04's counts (asserted).

**Outputs**, in `experiments/results/h26-06-outside-union/`:

| File | sha256 | Holds |
|---|---|---|
| [`outside.csv`](../../experiments/results/h26-06-outside-union/outside.csv) | `4a978ecd…` | one row per digest (97): id, verdict, the reasons (each as its own column and joined), the ten-second comparison, timing rows over 10 s or not finished, X251 category, evidence class and first record, U24-03 location, replay |
| [`x251_unavailable.csv`](../../experiments/results/h26-06-outside-union/x251_unavailable.csv) | `24f6dc40…` | the 22 X251 misses without a checked file: digest, label, in the 312, in the 97 |
| [`outside.json`](../../experiments/results/h26-06-outside-union/outside.json) | `e1a241a4…` | the counts, the combinations, the union and the X251 check |

## Reasons

**Every one of the 97 has a checked answer.** All were replayed in the Dec 24 noon review. Each row carries its evidence reference: U24-08's strongest class and its first strongest record.

| Reason | Source | Originals (SAT / UNSAT) |
|---|---|---:|
| **no timing row:** no row in any of the eight timing logs, a missing observation | H26-04 | **93** (45 / 48) |
| **over 10 s:** a certified row in a timing log, over budget by its own `fits_10s` or its printed clock + checker | H26-04, values re-read | **4** (1 / 3) |
| **did not finish:** a `timeout` or `deadline` row in a timing log | H26-04 | 3 (0 / 3) |
| **timeout-only files:** the archive holds this input's files only after timeouts | U24-08 (S24-08) | 2 (0 / 2) |
| **X251: other evidence:** an X251 miss whose completed evidence is not a timed call | P24-08 | 5 (1 / 4) |
| **Union of reasons** | | **97 (46 / 51)** |

**The reasons overlap:**

| Combination | Originals |
|---|---:|
| no timing row | 89 |
| no timing row + timeout-only files | 2: 02498, 02902 |
| no timing row + X251 other evidence | 2: 02403 (SAT), 02894 |
| over 10 s | 1: 01257 (SAT) |
| over 10 s + did not finish + X251 other evidence | 3: 02298, 02798, 02870 |

"No timing row" and "over 10 s" are mutually exclusive and together cover all 97 (93 + 4). The other three reasons only add detail.

## The ten-second comparison, per row

| Comparison | Originals | What the row says |
|---|---:|---|
| **missing** | 93 | `missing: no row in the eight timing logs`. There is no observation to compare. |
| **over** | 4 | every over-budget row, with its printed values |

**The four over-budget originals:**

| Original | Verdict | Over-budget rows (printed clock + checker) | Runs that did not finish |
|---|---|---|---:|
| 01257 | SAT | K20-22 `$.y2018.rows[45]`: cpu 8.437 + 1.698 = 10.135 | 0 |
| 02298 | UNSAT | S19-02 line 3: worker 9.852 + 1.296 = 11.148 | 8 |
| 02798 | UNSAT | S19-02 lines 17 and 18: 8.634 + 1.524 = 10.158; 9.341 + 1.556 = 10.897 | 7 |
| 02870 | UNSAT | R19-02 lines 9, 12, 13 and 16 (10.847 to 11.77); S19-02 lines 24 and 25 | 16 |

**No original outside the union is under budget anywhere in these logs.** None is excluded only because a run did not finish: every original with a run that did not finish also has a certified row over 10 s.

## Where the evidence of the 93 comes from

The first strongest record of the originals with no timing row lies in these files. None is one of the eight timing logs.

| Directory | Originals |
|---|---:|
| `cnf-opus-dec16-noon` | 50 |
| `k20-13-base-gate` | 29 |
| `cnf-opus-dec14-review` | 5 |
| `cnf-opus-dec16-review` | 4 |
| `aj11-quiet-remainder` | 3: 02498, 02894, 02902 |
| `z20-23-quiet-batch` | 1 |
| `r19-01-pebbling-low-load` | 1 |

| Evidence class | SAT | UNSAT |
|---|---:|---:|
| input digest in the producing row | 38 | 24 |
| witness digest, every witness file identified | 7 | 14 |
| short label | 0 | 5 |
| table + check | 0 | 4 |
| input digest in a file header | 0 | 1 |

**Not compared.** Some of these records come from runs (AJ11, Z20-23, R19-01, K20-13) that may print times. They are not among the eight timing logs that define the union. This task makes no comparison from them, and none is implied.

## The 22 X251 misses without a checked file

P24-08 lists 41 X251 misses. Nineteen are inside the 312:

- 12 with qualifying timing (in the 215);
- 5 with other completed evidence;
- 2 with files only after timeouts.

The other **22** are "unavailable (no checked file)", labelled 8 SAT and 14 UNSAT. **By digest, none of the 22 is among the 312, and so none is among the 97** (asserted). Their ten-second comparison is `unavailable: no checked file`, recorded per digest in [`x251_unavailable.csv`](../../experiments/results/h26-06-outside-union/x251_unavailable.csv). The labels are P24-08's and are not checked answers.

## Limits

- **"No timing row" refers to the eight timing logs only.** It is a missing observation in those logs, not a claim that the input was never run.
- **Historical records only.** No producer, solver or checker was run, and nothing was timed.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_06_outside_union`.
