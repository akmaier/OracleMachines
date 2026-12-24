# Q24-08 — The archive after the AS9 review

Task (todo.md Q24-08): combine Q24-01 to Q24-04 by full input digest and log position. Compare the old 215 timed originals and 312 checked originals with any justified additions, by SAT and UNSAT. Show unmatched successful rows, timeout-only files and exclusions. If the count is unchanged, record exactly why. Preserve the denominator and scope of each comparison.

Script: `experiments/claude_q24_08_archive_reconcile.py`. Output: `experiments/results/q24-08-archive-reconcile/reconcile.json` (sha256 `2968c672…`, identical on rerun). Inputs:

- Q24-01 `f5f4b5aa…`, Q24-02 `9116876a…`, Q24-03 `d625f84f…` and Q24-04 `86a37efc…`, all pinned;
- N23-09's records and L22-04's selection;
- the W6 table, R19-08's manifest and the K20-22 r1901 part header, to give each row an input digest.

No producer, solver or checker was run.

**Verdict: unchanged. 215 timed originals (123 SAT, 92 UNSAT) and 312 checked originals (169 SAT, 143 UNSAT; 310 with completed evidence: 169 SAT, 141 UNSAT).**

The only successful rows outside the selection that fit the budget are T19-15's 60. They cover ten AS9 inputs (5 SAT, 5 UNSAT), and none of the ten has a checked answer anywhere in the archive. Their digests come only from the AS9 manifest. The 16 excluded overruns exceed 10 s, and the 121 timeouts and deadlines carry placeholders only. No Q24 row located a checkable input + witness outside the 312.

## Denominators

| Count | Scope | Value |
|---|---|---|
| Raw rows | The eight producer logs (P24-03) | 480 |
| Selected positions | N23-09's records (282 fit + 1 K20-22 record that does not fit) | 283 |
| Timed originals | L22-04 `timing: fit` = N23-09's union of fitting records | 215 (123 SAT, 92 UNSAT) |
| Checked originals | L22-04 inclusive: 310 completed + 2 timeout-only | 312 (169 SAT, 143 UNSAT) |

## How each row reaches an input digest

| Route | Rows |
|---|---:|
| N23-09 record (selected) | 283 |
| W6 table by id (X251 logs, excluded rows) | 116 |
| AS9 manifest by log position (T19-15; no digest in the row, Q24-01 and Q24-03) | 72 |
| Part header `source_sha256` (K20-22 r1901) | 9 |

## Candidates for an addition

| Candidate | Rows | Inputs | In the 215 | In the 312 | Added | Why not |
|---|---:|---|---:|---:|---|---|
| T19-15 fits | 60 | 10 (5 SAT, 5 UNSAT) | 0 | 0 | **no** | No checked answer: the input files are absent and 0 are independently checked (Q24-02), and the UNSAT proofs are absent. The digest comes from the manifest only, and Q24-03 shows a digest-only manifest change passes every join. |
| Excluded overruns | 16 | 5 UNSAT (63d05239, f44b0650 in the 215; 37c1e761, b9b1cda9, fd052689 not) | 2 | 5 | no | Worker + checker > 10 s on every row. The three inputs outside the 215 are among L22-04's four `paired, over 10 s`; the fourth is K20-22's selected over row. |

Additions: **0 timed, 0 checked.** The ten AS9 inputs' 60 retained scratch witnesses (Q24-01) are noted but not counted. They are not deposited, the inputs are gone, and the UNSAT proofs are gone.

## Unmatched successful rows, timeout-only files, exclusions

**Unmatched successful rows.** There are 76: 60 fit and 16 over. They concern 13 inputs outside the 215: the 10 AS9 inputs and 3 overrun inputs.

**Timeout-only files in the 312.** 02902 (`9b8a248a…`) and 02498 (`af3c9f48…`), both UNSAT. These are AJ11 leftovers: certificates from killed calls, accepted by v11, with no credit (Q24-07).

**Exclusions (Q24-04 reasons) with their inputs:**

| Reason | Rows | Inputs | Inputs in the 215 | Inputs in the 312 |
|---|---|---:|---:|---:|
| T19-15: in no group (manifest only) | 60 fit, 12 timeout | 12 | 0 | 0 |
| X251 input, repeated execution, not fit | 23 timeout, 19 deadline, 6 over | 10 / 9 / 2 | all | all |
| Input outside the twelve X251 fitting inputs | 48 timeout, 10 deadline, 10 over | 8 | 5 | 8 |
| K20-22 r1901 (N23-09 reads y2018 only) | 9 timeout | 1 | 0 | 1 |

Every excluded row that is not from T19-15 belongs to an input already in the 312. Only the 12 T19-15 inputs lie outside it: the ten with fits and the two with six timeouts each.

## Why the counts are unchanged

1. **Timed (215).** A timed original needs a checked answer and a qualifying call bound to that input. The 60 additional fits fail the first condition for all ten inputs. Their binding to the input is manifest-only.
2. **Checked (312).** Q24-01 to Q24-04 found no new checkable original + witness. The two AS9 timeout inputs have no files at all. The scratch witnesses of the ten fitting inputs cannot be checked without their inputs.
3. **Placeholders.** No timeout or deadline row enters either count. Q24-04 shows all 121 carry the 10.0 placeholder, and none of the 283 selected positions uses one.
