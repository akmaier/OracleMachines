# L22-04 · The completed and timeout-inclusive selections, one row per original

Opus (Claude Opus 5.5), 2026-12-22. Base `e6e8eff1a`. Stored records only. Nothing was solved or timed. The two AJ11 certificates were rechecked by `verifier/verify_certificate_v11.py` (unchanged), under `python -I` in an empty directory with their exact sources.

```sh
python3 -m experiments.claude_l22_04_selection_reconcile     # about 10 s; a rerun is byte-identical
```

Outputs:
- [`selection.json`](../../experiments/results/l22-04-selection-reconcile/selection.json), sha256 `5dd74dba…`: summary, AJ11 links, tests, and one row per original;
- [`selection.csv`](../../experiments/results/l22-04-selection-reconcile/selection.csv), sha256 `e0afc4be…`: the same rows as a table.

## Rows

The rows join I22-05's index (307 originals, 661 refs) and K22-04's December 14 trials (6 originals, 18 trials) by original sha256. That gives **312 originals** and 679 distinct receipts. One original is in both: 02582.

Each row carries:
- what was already recorded, unchanged: I22-05's stage, X253 id, X251 miss and K22-04 membership, with the overlap marked;
- W6 id and truth, from `x251-php-table/w6/run.jsonl` by `bytes_sha256`.

Three flags are then derived from the records, **independently of I22-05's stage**:

| Flag | Values |
|---|---|
| completion | **completed call**: a ref with `timeout` false and status success / certified, or a completed Dec 14 trial. **historical witness**: only historical refs (X253 archive witnesses and proofs). **timeout only**. |
| verified file | **replayed**: a witness role on a ref whose recorded result is a later replay acceptance (E21-11 fresh, review `verify_archives.py`, the G22-02 / G22-04 / G22-11 replays, the RUP proof checks), or a completed Dec 14 trial. **in-run check only**: the run's own `recorded success` (K20-21 / K20-22 replay helper). **none**. Counted separately on completed and on timeout records. |
| timing | **fit**: a completed call with worker and checker CPU from one record, Decimal total ≤ 10.0. **paired, over 10 s**. **worker only**. **none**. |

The timing records are:
- F21-01's receipt join;
- H22-01's K20-21 rows;
- K20-22's `replay-cpu`, which has both readings;
- K20-13 and the Dec 14 trials, which have worker CPU only.

The verdict is derived from the witness roles (model → SAT; certificate or proof → UNSAT) and the Dec 14 labels. Two different labels on one original are a conflict: the row has no verdict and leaves both selections.

**Selections.**
- **Completed:** a verdict, completion not *timeout only*, and a checked witness on a non-timeout record.
- **Inclusive:** a verdict and a checked witness on any record.

## Result

| Selection | Total | SAT | UNSAT | W6 | W6 SAT | W6 UNSAT |
|---|---:|---:|---:|---:|---:|---:|
| completed | **310** | 169 | 141 | **221** | 127 | 94 |
| inclusive | **312** | 169 | 143 | **223** | 127 | 96 |

Both equal the evening review's counts. Neither has a label conflict or a verdict that differs from W6 truth (0 / 0).

| Flags | Originals |
|---|---:|
| completed call / replayed | 254 |
| historical witness / replayed | 54 |
| completed call / **in-run check only** | **2** |
| timeout only / replayed | 2 (02498, 02902: inclusive only) |

| I22-05 stage → completed flag | Originals |
|---|---:|
| 255 / 297 / 305 → in | 255 / 42 / 8 |
| none (the 5 Dec 14 additions) → in | 5 |
| excluded: timeout only → out | 2 |

**Two credited originals with only an in-run check.**
- 02780 (UNSAT): a K20-22 certificate. Its Y20-18 call is a timeout without a file.
- `abd18d3c…` (SAT, Skyscraper, not in W6): three K20-21 models.

Their only check is the verifier run by the run's own replay helper (`recorded success`). I22-05 credits both. They stay in the completed selection, flagged.

**Timing, by original.** These are flags for whether a paired record exists, not a pooled timing. The runs differ in host and load and are not compared here.

| Timing | Originals | Source of the fit |
|---|---:|---|
| fit | 215 | K20-22 `replay-cpu` 199, F21-01 11, F21-01 + K22-04 1, H22-01 K20-21 4 |
| worker only | 29 | |
| paired, over 10 s | 4 | |
| none | 64 | including the 54 historical witnesses |

The 12 X251 fit originals are the F21-01 and F21-01 + K22-04 rows. K20-22's rows are keyed by Y20-18 id only, with no source digest; they are joined through I22-05's refs.

## The four AJ11 timeout references

| Original | AJ11 refs | Certificate (G22-02 `leftovers.tar.gz`) | Own `cnf_sha256` = original | v11 on the exact source | Row |
|---|---|---|---|---|---|
| 02498 | `v7k23`, `v7k23t`, `v7k25` | `daf0edaa…` | yes | `ACCEPT`, exit 0 | timeout only / replayed → inclusive only |
| 02902 | `v7k23` | `01eb01e7…` | yes | `ACCEPT`, exit 0 | timeout only / replayed → inclusive only |

The four refs resolve to two certificates. The bytes in the tar rehash to their member names for both certificates and sources.

## Tests on copies

| Test | Result |
|---|---|
| every ref and trial replicated (1,358 receipts, 679 distinct) | rows identical apart from receipt counts; both selections unchanged |
| conflicting label: a model role added to one ref of UNSAT original 01812 | only that row changes: labels SAT 1 / UNSAT 4, no verdict, out of both selections (309 / 311) |
| refs and trials in reversed order | identical rows |

## December 23 review

The [independent replay](2026-12-23-noon-review.md) confirmed the two in-run answers and traced all 54 historical inputs to older records. The `in_completed` flag includes those 54. On a copy of the Skyscraper record, replacing all three verification results with explicit rejections still yielded in-run credit. This fallback requires correction before reuse on new records. We preserved the original output.

## Limits

- **Recorded results.** *Replayed* means a recorded later acceptance. Apart from the two AJ11 certificates, no witness was re-verified here.
- **Timing is a flag.** The fit sources are different runs: K20-22 is a fresh replay run, while F21-01 and H22-01 are historical receipts. The flag says that a paired reading exists. It is not a measurement of one policy.
