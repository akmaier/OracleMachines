# F25-01 — Corrected digest columns for the 282 positions

Task (todo.md F25-01): starting from E25-06 and the eight logs, keep the top-level and nested fields separate. Check the 9 top-level and 5 nested input digests and the 12 model or certificate digests, relate each to its exact position and record the unmatched rows. On copies, reject a wrong nested digest, conflicting fields and a witness digest substituted for an input.

Script: [`experiments/claude_f25_01_digest_columns.py`](../../experiments/claude_f25_01_digest_columns.py), base `ab230a696`. It runs in about a second, and two serial runs gave byte-identical outputs. E25-06's files are pinned and left unchanged.

**Outputs**, in `experiments/results/f25-01-digest-columns/`:

| File | sha256 | Holds |
|---|---|---|
| [`digest_columns.csv`](../../experiments/results/f25-01-digest-columns/digest_columns.csv) | `16b9fd02…` | one row per position (282), one column group per digest field |
| [`digests.json`](../../experiments/results/f25-01-digest-columns/digests.json) | `5722d316…` | input and log pins, counts, each of the 26 digests with its field, the 30 unmatched rows, the correction and the controls |

**Inputs**, each pinned by full sha256:

- E25-06's `fields.csv`;
- E25-05's `positions.csv` and `timing_companion.csv`;
- the C25-07 manifest;
- the Dec 23 evening review's verified records;
- the Dec 25 evening audit (`3edb6e49…`);
- D25-02's history references.

Each of the eight logs equals its D25-02 history revision, and its sha256 equals the evening audit's `log_sha256`.

## Fields

Every string value in each of the 282 rows was walked. A full 64-hex digest is accepted only in three fields, each kept in its own column group with its JSON path inside the row:

| Column group | Field in the row | Logs | Positions | Matched to |
|---|---|---|---:|---|
| `top_input_*` | `$.sha256` | D17-01 (8), R19-02 (1) | 9 | the source cnf: all equal |
| `nested_input_*` | `$.exit.last_event.sha256` | K20-20 | 5 | the source cnf: all equal |
| `witness_*` | `$.witness_sha256` | K20-21 | 12 | the retained model (6) or certificate (6) of the same run, tag and input: all equal |

No row holds a full digest in any other field, and no row has both an input digest and a witness digest. K20-21's `name` values are 16-hex prefixes of the source digest, not digests. They are recorded in `name_prefix` and all 12 match.

**The correction.** E25-06's `exec_input_digest` took only `$.sha256`. It was blank for the five K20-20 rows, whose input digest sits in the final event. All other digest values and later-record links in E25-06 agree with the new columns.

## The 26 digests

| Position | Original | Class | Field | Equals |
|---|---|---|---|---|
| `d17-01-ag1-repeats/runs.jsonl` lines 10, 11, 14, 15 | 02807 | exact, 3 × same run other tag | `$.sha256` | source cnf |
| lines 26, 27, 30, 31 | 02903 | exact, 3 × same run other tag | `$.sha256` | source cnf |
| `r19-02-low-load/runs.jsonl` line 1 | 02401 | exact | `$.sha256` | source cnf |
| `k20-20-exit-records/runs.jsonl` lines 10, 20, 28, 31, 32 | 02583, 02807, 02871, 02895, 02903 | unsupported | `$.exit.last_event.sha256` | source cnf |
| `k20-21-r1908-fresh/run.json` `$.rows[0,2,5,7,8,10]` | `abd18d3c…`, `4779d39e…` (SAT) | 2 exact, 4 same run other tag | `$.witness_sha256` | retained and selected `model.json` |
| `$.rows[1,3]` | `a2e7b373…`, `992c071e…` (UNSAT) | exact | `$.witness_sha256` | retained and selected `cert.json` |
| `$.rows[4,6,9,11]` | the same two UNSAT | different set | `$.witness_sha256` | retained `cert.json`, not the selected one |

**Certificates.** All six certificates name a separate proof. Their `rup` digests are in `proof_sha256_later`, taken from the retained records, because the log has none.

**The 215 chosen calls** split as in the evening audit:

- 4 log a witness: two SAT models and two certificates;
- 3 log a top-level input only;
- 208 log no full digest.

None of the chosen calls is a K20-20 row.

## Unmatched rows

The 30 positions without a retained record of the same run, tag and input:

| Run | Positions | Logged digest | Retained records of the same input in other runs |
|---|---:|---|---|
| K20-20 | 5 | nested input, equal to the source | 3–6 per input |
| T19-23 | 25 | none | 3–6 per input |

For the five K20-20 rows the input is identified, but the model is not: no record from that run and tag holds one. Every unmatched row is listed in `digests.json` with its position, tag and input digest.

## Controls

Each control changes one row in a disposable copy of the original log, then rebuilds the columns for that log. The validator applies only semantic rules:

- An input field must equal the source cnf.
- Top-level and nested inputs must agree.
- A witness field must equal the retained model or certificate of that run and tag, never the input.

Each control was rejected at exactly the changed position, and the original logs stayed equal to HEAD.

| Control | Row | Rejected with |
|---|---|---|
| Wrong nested input digest (another source's digest) | K20-20 line 10 | nested input is not the source cnf |
| Top-level input added, conflicting with the nested one | K20-20 line 10 | top-level input is not the source cnf; top-level and nested input digests conflict |
| Selected model digest substituted for the input | D17-01 line 10 | top-level input is the model.json digest, not the input |
| Input digest substituted for the witness | K20-21 `$.rows[0]` | witness field holds the input digest |

## Limits

- **Identity at execution.** A logged digest shows which bytes the run identified, not that the retained file was the file used. For the six certificates the proof bytes are identified only by later records.
- **No new measurements.** No producer, solver or checker was run, and no timing was redone.

Reproduce from the repository root: `python3 -m experiments.claude_f25_01_digest_columns`.
