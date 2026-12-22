# J22-05 · X255's two grid logs, row by row

Opus (Claude Opus 5.5), 2026-12-22. Base `60e34648c`. Records only: no solver run, no timing.

```sh
python3 -m experiments.claude_j22_05_x255_grid_duplicates     # < 1 s; a rerun is byte-identical
```

Output: [`grid.json`](../../experiments/results/j22-05-x255-grid-duplicates/grid.json), sha256 `3e72c413…`. It holds the summary, every matched pair with all recorded fields of both arms in both logs, and every CPU difference.

## Matching

The two logs:
- **Run 1:** `grid-run1/panels.jsonl`, 94 rows.
- **Run 2:** the `x246` rows of X255's `panels.jsonl`, 94 rows.

Rows are matched by (set, id, run), where run `''` is the first trial and `_r0` / `_r1` are the selective repeats.

| | Count |
|---|---:|
| Matched pairs | **94** (90 first trials + 4 repeats) |
| Only in run 1 / only in run 2 | 0 / 0 |
| Duplicate keys in either log | 0 |
| Violations of X240's repeat rule | 0 (a discordant first trial has exactly `_r0` and `_r1`; a concordant one has none) |
| Same arm order inside the row | 94/94 |

Both logs repeat the same two inputs, `bubble_2_80` and `bubble_3_48`.

## Field by field

Fields are compared exactly as stored: `result`, `route`, `cpu` as the written float, `replay` and `stderr`. An absent field is compared as absent. Nothing is rounded.

| | Candidate `v7k22c` | Reference `v7k22g` |
|---|---:|---:|
| Status equal | **94/94** | **93/94** |
| `route`, `replay`, `stderr` equal; same field set | 94 | 93 |
| Both certified | 58 | 53 |
| Both certified **and CPU equal** | 1 (`totalizer_3_80`, 8.189 s) | 0 |
| Both timeout (CPU 10.0 = the cap in both) | 36 | 40 |
| CPU equal, all rows | 37 | 40 |
| CPU different | **57** | **54** |

Some 58 rows differ in CPU in at least one arm. Across the 111 differing receipts the change from run 1 to run 2 ranges from −0.273 s to +0.474 s, with a median absolute difference of 0.058 s.

Apart from the cap, the only equal CPU is that one candidate reading at 8.189 s. All 76 equalities on the cap are timeouts recorded as `10.0` in both logs.

The four repeats:

| Input, trial | Reference, run 1 | Reference, run 2 | Candidate, run 1 / run 2 |
|---|---|---|---|
| `bubble_2_80` `_r0` | certified 9.981 | certified 10.019 | certified 7.637 / 7.861 |
| `bubble_2_80` `_r1` | **certified 10.031** | **timeout 10.0** | certified 7.591 / 7.668 |
| `bubble_3_48` `_r0` | timeout 10.0 | timeout 10.0 | certified 9.174 / 9.176 |
| `bubble_3_48` `_r1` | timeout 10.0 | timeout 10.0 | certified 8.607 / 9.081 |

## The differing reference repeat, from recorded fields only

`x246:bubble_2_80`, trial `_r1`:

| | Run 1 | Run 2 |
|---|---|---|
| result | certified | timeout |
| route | `shape+canon` | null |
| cpu | 10.031 | 10.0 |
| replay | `cert:ok` | absent |
| stderr | absent | null |

The reference's six trials on this key:
- **Timeouts:** 10.0 on both first trials and on run 2 `_r1`.
- **Certified:** 9.981, 10.019 and 10.031.

Every certified reading lies within 0.031 s of the cap, and two exceed 10.0 s. The candidate certified on all six trials, at 7.591–7.963 s, and the arms ran in the same order in both logs. No recorded field (load, wall time, a limit) separates the certified 10.031 s outcome from the 10.0 s timeout. The records show only that the reference sits on the 10 s cap for this input.

## Copies

| Copy of run 2 | Detected as |
|---|---|
| `x246:bubble_2_80` `_r1` removed | **omitted repeat**: key only in run 1, and the discordant first trial has only `_r0` |
| first `x246` row (`sinz_2_32`, `''`) duplicated | **duplicate key** `x246:sinz_2_32:''` in run 2 |
| stored logs | neither: 0 duplicate keys, 0 omitted, 0 repeat-rule violations |

## Relation to the noon review

The review reported that all 94 candidate outcomes agree, that worker CPU differs on 57 rows, and that one reference repeat changes status. These figures reproduce, with one difference in what is counted. The 57 is the number of candidate receipts whose CPU differs. Counting both arms, 58 rows differ, and the reference has 54 differing receipts.

## Limits

- **Only the two X255 grid logs.** The X255 log's other 180 panel keys have no second X255 log to match against.
- **CPU differences are reported, not explained.** The receipts record no load, wall time or limit field.
