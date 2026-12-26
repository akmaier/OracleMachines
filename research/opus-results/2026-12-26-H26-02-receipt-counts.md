# H26-02 — Exact receipt counts and clean rejection of invalid rows

Task (todo.md H26-02): use a separate module. Require exact integer counts in both nested maps. Test floats, booleans, nulls, missing keys, extra keys and repeated keys. Never recount an ill-typed row. Test lists and objects in every receipt field, including ID and verifier. Retain all 212 links, all G26-02 controls and the independent review examples.

**The problem.** The [early review](2026-12-26-early-review.md) found two faults in G26-02's link check:

- It compared the nested counters `results` and `verifiers` with `==`, so a count of 1 written as `true` or `1.0` passed.
- A receipt whose `id` or `verifier` was a list raised a `TypeError` while the receipts were recounted.

**Files and base.** Base `ae68ada26`. G26-02 is imported unchanged (sha256 `a7f01fe3…` pinned).

| File | sha256 | Holds |
|---|---|---|
| [`experiments/claude_h26_02_receipt_counts.py`](../../experiments/claude_h26_02_receipt_counts.py) | `d24816d2…` | the module and its command |
| [`h26-02-receipt-counts/controls.json`](../../experiments/results/h26-02-receipt-counts/controls.json) | `53221631…` | the retained links, the G26-02 controls, the review examples and the 79 typed copies, each with its exit status and output |

The build runs in about 11 s, serially; every copy goes through the command in its own process. Two runs gave a byte-identical `controls.json`.

## The check

```sh
python3 -B -m experiments.claude_h26_02_receipt_counts --check [DIR]
```

`DIR` holds `replay.json` and `locations.tsv`; without `DIR` the reviewed files are checked. The command prints `OK` or each error.

**Exit status:**

- **0** — `OK`.
- **1** — errors were found.
- **3** — usage error: a missing or non-directory `DIR`, extra arguments, or no `--check`.

**A strict structural pass runs first** on `replay.json`:

| Part | Requirement |
|---|---|
| JSON | Strict UTF-8. Repeated keys are rejected at every depth. `NaN` and `Infinity` are rejected. |
| Top level | An object with exactly `checked`, `locations`, `locations_tsv`, `originals`, `receipts`, `results` and `verifiers`. The three counts are `int` (not `bool` or `float`), `locations_tsv` is `str`, `receipts` is a list, and `results` and `verifiers` are objects. |
| Counts | Every value in `results` and `verifiers` is an `int`, not `bool`, `float` (including `1e0`), `null`, string, list or object, and is ≥ 0. |
| Receipts | Every receipt is an object with exactly `evidence`, `id`, `line`, `result`, `verdict` and `verifier`. `line` is `int`; the rest are `str`. |

**An ill-typed file is never recounted.** If any requirement fails, every failure is printed with its JSON path. The output then ends:

```
not checked: links and counts (replay.json is not well-typed, so no row is counted)
```

The links and counters are not evaluated, so no ill-typed row enters a count.

**A well-typed file goes on to G26-02's check, unchanged.** That covers the links, the recount and the review's totals. Its recount is now exact, because every count is an `int`. Missing or extra keys in `results` or `verifiers` (including an extra key with value 0) are caught by that recount.

A guard reports any unexpected exception inside G26-02's check as `checker error: …` (exit 1). It never fired in the controls.

## Retained results

**The 212 links.** On the reviewed files the command prints `OK` (exit 0). The 212 links joined by G26-02's `validate()` reproduce G26-02's [`links.tsv`](../../experiments/results/g26-02-replay-links/links.tsv) byte for byte (`344feb38…`): 212 links on 209 originals.

**All 13 G26-02 controls.** Each copy is rebuilt with G26-02's own `control()` function. This check gives the same exit status and the same error lines as recorded in G26-02's [`controls.json`](../../experiments/results/g26-02-replay-links/controls.json) (`e16280de…`): `unchanged` passes, and the other 12 are rejected.

**The early review's examples.** These are the nine copies from [`controls.py`](../../experiments/results/cnf-opus-dec26-early-review/controls.py), each written with `json.dumps` next to the reviewed table:

| Example | G26-02 (review) | H26-02 |
|---|---|---|
| unchanged | exit 0 | exit 0, `OK` |
| `results` count one as `1.0` | exit 0, `OK` | **exit 1**: `$.results['alternate SAT']: float 1.0, expected int` |
| `results` count one as `True` | exit 0, `OK` | **exit 1**: `bool True, expected int` |
| `verifiers` count one as `1.0` | exit 0, `OK` | **exit 1**: `$.verifiers['verifier/verify_certificate_v4.py']: float 1.0, expected int` |
| `verifiers` count one as `True` | exit 0, `OK` | **exit 1**: `bool True, expected int` |
| `results` count one as `2` | exit 1 | exit 1 (recount mismatch) |
| list for `id` | `TypeError` traceback | **exit 1**: `$.receipts[0].id: list [], expected str`; not recounted |
| list for `verifier` | `TypeError` traceback | **exit 1**: `$.receipts[0].verifier: list [], expected str`; not recounted |
| changed result | exit 1 | exit 1: `result 'rejected', the line links to 'accepted'` |

## Typed copies

Each copy below changes `replay.json` and keeps the reviewed table. **All 79 are rejected with exit 1 and no traceback.**

For every ill-typed copy, the build asserts two things:

- the last line is the `not checked` line;
- no line contains a recount.

| Group | Copies | What |
|---|---:|---|
| Ill-typed count | 28 | In both `results['alternate SAT']` and `verifiers['…v4.py']`: `true`, `1.0`, `null`, `"1"`, `[1]`, `{"n": 1}`, `-1`, `NaN`, `1e0` (18). `checked`, `originals` and `locations` as a float, `true` or `null` (9). `locations_tsv` as a list (1). |
| Repeated key | 4 | in `results`, in `verifiers`, `checked` at the top level, and `id` inside a receipt; rejected while parsing |
| Missing key | 2 | top-level `results`; `verifier` in a receipt |
| Extra key | 2 | at the top level; in a receipt |
| Ill-typed receipt field | 30 | every field of two receipts (0 and 121) as a list and as an object, each holding the right value (24). `line` as `2.0`, `true` and `"2"`; `id` as `null` and `3`; `verifier` as `null` (6). |
| Ill-typed receipt | 5 | a receipt as a list or `null`; `receipts` as an object; `replay.json` as a list; `replay.json` not UTF-8 |
| Well-typed but wrong | 8 | in each map: a key missing, an extra key with 0, an extra key with 1, a count changed to 2. These reach G26-02's exact recount and fail there. |

**Lists and objects that hold the right value are rejected too.** For example, `receipts[121].id` as `["02160"]` or `{"value": "02160"}` gives `$.receipts[121].id: list ['02160'], expected str` and is not counted.

The reviewed `replay.json` and `locations.tsv` were hashed after the build and are unchanged.

## Limits

- **Only `replay.json` gets the new structural pass.** `locations.tsv` keeps G26-02's checks: exact header and width, the reviewed digest, and unique (id, omitted) pairs.
- **This is not yet in the reader.** H26-01's reader still calls G26-02's check through G26-08. H26-03 combines the two corrections.
- **No new runs.** No producer, solver or answer verifier was run.

Reproduce from the repository root: `python3 -B -m experiments.claude_h26_02_receipt_counts`.
