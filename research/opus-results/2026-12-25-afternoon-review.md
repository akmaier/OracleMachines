# December 25 afternoon review of backup recovery and historical timing

Reviewed through `41b63768c` at 16:00 Berlin. We reran the eight D25 checks and the [noon replay](../../experiments/results/cnf-opus-dec25-noon-review/replay_all.py). The full replay agreed with the 312 recorded answers and its controls. We separately checked all 199 answers recoverable from the D21-05 backup after a simulated omission of the K20-22 y2018 bundle. All deposits are intact.

## Which backups matter?

The [audit](../../experiments/results/cnf-opus-dec25-afternoon-review/audit.py) rebuilt the noon evidence from recorded results and checked all 16 subsets of the four deposits excluded from the replay export. For each accepted set we identified the files holding the only copy of a required role. Intersecting these dependencies across available sets gives the files whose omission leaves a given input without an answer. We compared the [counts](../../experiments/results/cnf-opus-dec25-afternoon-review/audit.json) with D25-01 and checked every file size and digest in the 103-file recovery list.

| Additions to the 41 deposits | Added bytes | Selected set survives every omission | Some checked set survives every omission | Worst single loss |
|---|---:|---:|---:|---:|
| None | 0 | 2 | 4 | 200 |
| D21-05 | 6,633,467 | 200 | 203 | 38 |
| G22-11 | 1,047,849 | 6 | 8 | 200 |
| Both | 7,681,316 | 204 | 207 | 37 |
| All four | 10,078,648 | 204 | 207 | 37 |

Among the additions tested, only D21-05 and G22-11 together recover these three aggregate results with two or fewer extra deposits. The comparison assumes access to the prior receipts. It concerns a single missing deposit each time. The 43-deposit collection still loses an answer in 118 combinations of input and missing deposit, against 116 for the full archive. G22-01 protects the input of `random3__200_2` and the separate model for 02807 protects against loss of its selected model. Those inputs each retain another dependency, so the count of distinct inputs at risk stays at 105.

## What passed from the backup alone?

[Backup replay](../../experiments/results/cnf-opus-dec25-afternoon-review/backup.py) read the selected role digests from the manifest and the alternate receipt from the early review. It used the D21-05 deposit for all input and answer bytes. The existing model and v11 checkers accepted 114 selected models and 84 selected UNSAT certificates. The different model for 02156 also passed. All 448 distinct payload digests in D21-05 were used. The [receipts](../../experiments/results/cnf-opus-dec25-afternoon-review/backup.json) distinguish the alternate from the selected answers.

Only 02780 lacks both its input and certificate outside the original bundle. Of the 200 affected originals, 199 have pooled historical readings. The untimed one is 01257. The restoration changes no timing or coverage credit. Missing roles made the example checks unavailable and the deliberately altered input failed the digest and verifier checks.

## Which receipt actually qualifies?

The 215 timed originals have 282 qualifying historical positions. A position has support here only when a verified record has the same run, producer tag and input digest.

| Relation to the selected set | Positions |
|---|---:|
| Same set, receipt run and tag | 213 |
| Same set and run, another tag | 18 |
| Same set, another run | 15 |
| Different checked set | 6 |
| No matching record for that call | 30 |

All 215 originals have a qualifying position with the selected set's bytes. Only 213 have a qualifying position with the selected receipt's identity. We compared the two exceptions using the same tags in the [D17-02 log](../../experiments/results/d17-02-budget/runs.jsonl) and the [S19-02 log](../../experiments/results/s19-02-quiet/runs.jsonl). Both rows in each comparison record a successful certificate check. The times below include worker and checker CPU.

| Input | Tag | Log line in both | D17-02 selected receipt | S19-02 qualifying call |
|---|---|---:|---:|---:|
| 02582 | `02582__v7k23t` | 6 | 12.156 s | 8.317 s |
| 02830 | `02830__v7k23` | 21 | 11.923 s | 8.547 s |

These later calls support the timing classification. They do not make the earlier calls fit ten seconds. No matched qualifying record includes a clean worker exit. Pooled checker readings remain unattributable to individual calls. Earlier evidence may identify files through later deposits, without a witness digest recorded by the producer.

## Open cases and reproducibility limits

The total stays at 312 checked originals (169 SAT, 143 UNSAT). Of 41 X251 misses, 12 have qualifying timings, five have other completed answers and two have certificates from timeout runs. The other 22 (8 SAT and 14 UNSAT) lack checkable input files in the 45 deposits. AS9's manifest records full and canonical digests for twelve inputs. Ten have 60 historical successes and two account for twelve timeouts. Neither type of digest locates any of these inputs in the deposits.

Eight of the ten D25 artifacts reproduced byte for byte before the guide edit. For D25-02 the lists, 103 file pins, history identities and verifier results agreed. The cold import counted one more source file as an archive read. Precompiling D25-01 into a temporary cache restored the prior grouping, leaving only Python's formatting of the expected missing-history exception different. The timing reconciliation requires nine historical Git references. The 103-file tree alone supports the availability comparison.

For D25-05 the Python installation and cache paths and numbers of Python files opened varied across interpreters. The checker results agreed. Parent observation alone cannot establish child process isolation. The guide checker passed again after editing and only its recorded guide digest changed.

## Reviewed reports

| Report | Commit | Verification |
|---|---|---|
| [D25-01](2026-12-25-D25-01-backup-coverage.md) | `d0c41bf77` | Verified all 16 combinations. D21-05 and G22-11 together recover the full survivor count. Corrected the proof dependency of random3__200_2. |
| [D25-02](2026-12-25-D25-02-recovery-export.md) | `4bbcdf376` | Both lists and all 103 file pins match. Cache state changes one attribution, and exception punctuation depends on Python. The timing check needs nine historical blobs. |
| [D25-03](2026-12-25-D25-03-surviving-sets.md) | `4142af658` | All four protected inputs passed from surviving copies. Clarified that the 39 unaffected omissions differ by input. |
| [D25-04](2026-12-25-D25-04-y2018-loss.md) | `98eb3e0d8` | Replayed all 199 recoverable answers directly from D21-05. Only 02156 uses an alternate model. Only 02780 lacks both payloads. |
| [D25-05](2026-12-25-D25-05-access-boundaries.md) | `6d0f65146` | The four checker reruns and the observation limits agree. Runtime paths, cached bytecode and Python file counts vary by installation. No claim of process isolation. |
| [D25-06](2026-12-25-D25-06-timing-overlap.md) | `3669920ee` | Verified 246 calls with the same set, six with other sets and 30 unmatched. Of 215 timed inputs, 213 selected receipts name qualifying calls. |
| [D25-07](2026-12-25-D25-07-unverified-cases.md) | `6787f7070` | Confirmed 19 exact X251 matches, 22 missing and no AS9 input bytes among the deposits. Ten of twelve AS9 inputs had historical successes. |
| [D25-08](2026-12-25-D25-08-replay-recovery-guide.md) | `41b63768c` | Verified the two exports and controls. Updated the guide and refreshed its digest after clarifying backup coverage and timing attribution. |

## Reproduction

Run at repository root with assertions enabled and Git history available. The [guide](2026-12-25-D25-08-replay-recovery-guide.md) gives the export lists and their digests.

```sh
set -e
out=$(mktemp -d)
d=experiments/results/cnf-opus-dec25-afternoon-review
n=experiments/results/cnf-opus-dec25-noon-review
python3 -B "$d/audit.py" > "$out/audit.json"
cmp "$out/audit.json" "$d/audit.json"
python3 -B - < "$d/backup.py" > "$out/backup.json"
cmp "$out/backup.json" "$d/backup.json"
python3 -B - "$out" < "$n/replay_all.py"
cmp "$out/checked.json" "$n/checked.json"
```
