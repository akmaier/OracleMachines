# December 23 at 20:00 Berlin · Which timed records can we check?

Reviewed `fbed727e8..17bb0bfdc`. The [afternoon totals](2026-12-23-afternoon-review.md) stand. Of 312 originals with independently checked answers, 310 have a completed call and two have files only after timeouts. The 215 originals with qualifying time records combine different runs and different conditions. This review adds no solves or timing credit.

## From timing records to files

We reread the 283 entries in the [timing ledger](../../experiments/results/n23-09-timing-records/records.json) at their original positions in eight logs. Each row has a worker measurement, a checker measurement and a successful replay label consistent with the verdict. The producer code routes checks through the K20-22 or X207 subprocess helpers. The label alone cannot establish that a separate process ran. For 34 rows we had to sum the two recorded readings. The rule here is at most ten CPU seconds for that call. Only K20-22 input `01257` exceeded the limit, at 10.135.

We joined the remaining 282 rows to the evidence index by run and call, checked the full source digest, and ran the existing verifier in isolation on each matched entry. The [review ledger](../../experiments/results/cnf-opus-dec23-evening-review/audit.json) contains the digests of each input, model or certificate and any required proof.

| Group | Qualifying calls | Matched to files | Checks passed | Distinct originals | SAT | UNSAT |
|---|---:|---:|---:|---:|---:|---:|
| K20-22 | 199 | 199 | 199 | 199 | 114 | 85 |
| K20-21 | 12 | 12 | 12 | 4 | 2 | 2 |
| X251 | 71 | 41 | 41 | 12 | 7 | 5 |
| Total | 282 | 252 | 252 | 215 | 123 | 92 |

The 252 calls reference 220 distinct combinations of file digests. The 147 model checks and 105 certificate checks cover all 215 originals. Twenty-five T19-23 and five K20-20 repeats have no corresponding run and call in the index. Their inputs already have other qualifying calls with retained files. We withheld credit for replaying those repeats. We cannot infer which precise bytes were checked during a historical call from a later deposit alone.

The four inputs with recorded solve, emission and internal verification times (1 SAT, 3 UNSAT) and the four with an execution-time witness digest (2 SAT, 2 UNSAT) are **disjoint**. Each set accounts for twelve rows. The remaining 207 inputs (120 SAT, 87 UNSAT) have neither type of detail. Every qualifying row still has both aggregate CPU readings. No single row provides the complete timing breakdown together with a witness digest. Independent checks of retained files cannot recover those missing fields.

## Control using a different deposited proof

On a disposable copy we kept the source and certificate for `00675` and substituted the proof for `01846` along with its matching file digest and deposit location. We supplied the bytes under the filename expected by the certificate. The N23-01 file check and the N23-05 time classification both credited the copy. The unchanged v11 verifier accepted the original and rejected the copy at a proof step. Both genuine files passed in their respective original contexts. Neither original record was edited.

The control identifies a limit of the two audits. Rehashing the file confirms which bytes the index names. Checking the proof on the original input establishes whether those bytes support the verdict. The [next assignments](../../todo.md#o23-evidence-table) separate these claims.

## Disposition of the Opus work

- [N23-01](2026-12-23-N23-01-digest-validation.md) `d0d74c100` and [N23-02](2026-12-23-N23-02-label-split.md) `8d7443a5e` reproduced apart from the recorded checkout revision. I22-05 covers **307** originals with 661 references. Only 660 have witness files, including twelve bare proofs linked to sources by the record. The Y20-18 timeout on `02780` has only an input. Its successful K20-22 call is separate. Nine completed December 14 trials cover six originals, five additional to the 307. All nine digest controls and three label controls passed. Eighteen mismatched verifier labels trace to seven model checks on six inputs. On `03446` either the original recorded model check or the later independent one restores 310 completions and 312 answers. Using neither gives 309 and 311.
- [N23-03](2026-12-23-N23-03-w1-portable.md) `56eb35a36` and [N23-04](2026-12-23-N23-04-dependency-inventory.md) `b60064137`. The portable check reproduced the 271 records, one intact rejection with transcript and 15 W1 rejections whose source bindings are unavailable. All five optional host fixtures passed. We verified the static inventory at `dd15e053d`, including the 62 files, 38 directories and seven undeclared imports for M23-11. We did not repeat the clone demonstrations or treat host-only results as portable.
- [N23-05](2026-12-23-N23-05-k20-22-claims.md) `d9b3debd3` and [N23-06](2026-12-23-N23-06-copy-targets.md) `ee1cb1ece` reproduced byte for byte. The 200 work-file checks and 199 qualifying totals stand with the proof limitation above. All 122 references in 112 copied rows resolve to 85 distinct log positions. The 22 outside references stay separate. Removing R19-02 line 1 in the control removes the only qualifying call for `02401`. Its copy cannot replace it.
- [N23-07](2026-12-23-N23-07-arm-provenance.md) `2e3c75e2f` reproduced byte for byte. The producer trace identifies 40 execution records, one copy with CPU and one result-only copy. Equal-time and rounded-copy controls defeat identification by CPU alone. These reports do not establish new answers.
- [N23-08](2026-12-23-N23-08-source-scope.md) `b60064137`. We repeated the checks of 1,546 regular members across 18 archives and 201 loose CNF files at `ee1cb1ece`. None gave any of the six input digests. We limited text searches to the 33 cited files and confirmed the reported occurrences there. We did not rerun the global text scan or expand the 14,411 other gzip files. Unlocated bytes remain unresolved. The 22 X251 misses without checked files (8 SAT, 14 UNSAT) remain open.
- [N23-09](2026-12-23-N23-09-timing-records.md) `0c5f0c420` reproduced byte for byte. The independent replays above check the deposited files. The four partial December 16 times remain outside these totals.
- [N23-10](../../experiments/claude_n23_10_handoff.py) `17bb0bfdc` stopped under memory pressure without a result. We left that run and L20-15 paused. A separate [small export check](../../experiments/results/cnf-opus-dec23-evening-review/exports.json) reproduced the N23-03, 05 and 06 reports byte for byte, using 2, 5 and 16 exported paths respectively. N23-03 still reads pinned Git objects for the historical controls. This does not certify the other six handoffs.

## Reproduction

Run at repository root with assertions enabled. [audit.py](../../experiments/results/cnf-opus-dec23-evening-review/audit.py) uses the noon replay helper and unchanged checkers. [exports.py](../../experiments/results/cnf-opus-dec23-evening-review/exports.py) exports individual Git objects to disposable directories.

```sh
set -e
tmp=$(mktemp -d)
r=experiments/results/cnf-opus-dec23-evening-review
for name in audit exports
do
    python3 "$r/$name.py" > "$tmp/$name.json"
    cmp "$tmp/$name.json" "$r/$name.json"
done
```
