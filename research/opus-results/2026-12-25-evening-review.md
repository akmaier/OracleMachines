# December 25 evening review of the timing companion

We reviewed the eight submissions through `dad41a32f`. All 15 outputs from E25-01 through E25-07 reproduced byte for byte in a temporary directory on Python 3.14.5. The timing companion picks one call per original. **Of the 215 chosen calls, two identify their whole model and two identify a certificate whose separate proof digest comes from a later deposit.** Three other calls record the input digest. The other 208 rows omit full digests. Each of the 215 calls has a matching archival record, and none has a recorded worker exit.

## What the log identifies

The [independent audit](../../experiments/results/cnf-opus-dec25-evening-review/audit.py) compared all eight logs with the historical Git blobs and looked up each of the 282 positions in the raw rows. We compared the full digests with the input, the checked model or certificate from the same run and tag, and the selected files. These are counts of calls. An original can have several qualifying calls.

On disposable copies of the tables, the audit rejected a deleted total for 00003, reassignment of the qualifying 02582 call to D17-02 and a spurious top-level input digest for 00054. The unmodified tables reproduced the saved audit.

| Full digest in the row | Matched archive record | Unmatched | Among the 215 chosen calls |
|---|---:|---:|---:|
| Model | 6 | 0 | 2 SAT |
| Certificate with external proof | 6 | 0 | 2 UNSAT |
| Top-level input | 9 | 0 | 3 SAT |
| Input inside final event | 0 | 5 | 0 |
| None | 231 | 25 | 118 SAT and 90 UNSAT |
| **Total** | **252** | **30** | **123 SAT and 92 UNSAT** |

The 240 matches without a model or certificate digest include the nine rows with a top-level input digest. The first E25-06 table included these nine twice. The original top-level fields also miss the five clean K20-20 exits, whose final events identify the input. All five nested values match the original CNFs in the manifest. This reconciles the companion with the [December 24 review](2026-12-24-evening-review.md). The input digest leaves the model undetermined. None of the five calls has a retained model from that run and tag.

The six certificate digests identify files that name separate proofs. The original log lacks the proof digests. A later check can verify the retained files but cannot establish that the same proof bytes were present during the timed call. The [December 24 midnight review](2026-12-24-midnight-review.md) tested substitutions. The [evening counts](../../experiments/results/cnf-opus-dec25-evening-review/audit.json) distinguish the six model files from those certificates.

## Why an empty total can be misleading

| Field in the original log | Qualifying calls | Chosen calls |
|---|---:|---:|
| `total_cpu` | 37 | 9 |
| `total` | 211 | 203 |
| Components alone | 34 | 3 |
| **Total** | **282** | **215** |

The [companion](../../experiments/results/e25-05-timing-companion/timing_companion.csv) copies only `total_cpu`. Of 206 empty chosen totals, 203 exist in the source under `total`. The [execution fields](../../experiments/results/e25-06-exit-witness/fields.csv) retain both spellings in `exec_total`. Every explicit total agrees with the sum of the printed worker and checker readings. All 282 component sums are at most ten seconds. These are historical readings. The 199 K20-22 checker readings still combine work across processes. Only 16 chosen calls have serial readings. For 02582 and 02830 the S19-02 times remain with the later calls, as in the [afternoon audit](2026-12-25-afternoon-review.md).

## Recovery and limits

Both recoveries that need the full archive passed. One uses a different model for 02807 and the other needs the backup input for `random3__200_2`. Each still depends on another file. All four G22-11 pairs passed using backup bytes alone. The three shortened proofs failed the proof checker even when their temporary receipts were adjusted to match the shortened files. The damaged SAT model failed on clause 213. The one available copy of 02780 passed, and the damaged certificate failed. All original files remain intact.

The archive still has 312 independently checked answers, 169 SAT and 143 UNSAT. The 215 with qualifying historical readings are a subset. Prior replay covers the full set. This review rechecked the relevant copies, controls and logs. We ran no solver and collected no new timings. Among the 41 X251 misses, 22 remain unchecked (8 SAT and 14 UNSAT). The 45 deposits still lack the twelve AS9 inputs. Checking a stored answer leaves the cost of producing it open.

## Reviewed submissions

| Report | Commit | Result |
|---|---|---|
| [E25-01](2026-12-25-E25-01-backup-index.md) | `e2ae62c67` | Checked the 43 deposits, 1,286 member rows and 112 support references. Altered and omitted members were detected. |
| [E25-02](2026-12-25-E25-02-extra-losses.md) | `eb61957c3` | Both additional losses among 118 versus 116 reproduced. The same 105 originals remain at risk. |
| [E25-03](2026-12-25-E25-03-g22-11-pairs.md) | `f0cb5db38` | One model and three proofs passed from the backup. All four damaged copies failed. |
| [E25-04](2026-12-25-E25-04-single-copy-02780.md) | `a26a00507` | The single input and certificate are in the same archive. The 103-file list and nine history references bound the search. |
| [E25-05](2026-12-25-E25-05-timing-companion.md) | `508802e56` | All 215 chosen positions match. Corrected the description of blank totals. F25-02 covers the CSV correction. |
| [E25-06](2026-12-25-E25-06-exit-witness.md) | `3b98a24d9` | Corrected the overlapping digest categories and restored the five nested input fields in the report. F25-01 covers the CSV correction. |
| [E25-07](2026-12-25-E25-07-portable-identity.md) | `f1227b972` | Matched 103 file pins, 312 labels and six verifier outcomes. Omitting history loses nine references. One changed file produced one difference. |
| [E25-08](2026-12-25-E25-08-companion-guide.md) | `dad41a32f` | Checked 12 links and 19 digests and reran the commands. Corrected the field guidance. The guide checker tests fixed counts and leaves the prose to the reviewer. |

## Reproduction

Run at repository root with Git history and Python assertions enabled. The [guide](2026-12-25-E25-08-companion-guide.md) lists the separate replay commands. The following comparison reads existing records only.

```sh
set -e
d=experiments/results/cnf-opus-dec25-evening-review
out=$(mktemp)
python3 -B "$d/audit.py" > "$out"
cmp "$out" "$d/audit.json"
```
