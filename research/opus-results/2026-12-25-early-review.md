# December 25 early review of alternative answers in the archive

Reviewed through `4f7837501`. All eight A25 scripts reproduced their ten outputs byte for byte in a temporary directory. The [December 24 noon replay](../../experiments/results/cnf-opus-dec24-noon-review/replay.sh) and the December 23 evening, December 24 afternoon, December 24 evening and December 25 midnight reviews reproduced their saved results. The SAT and UNSAT examples in the [offline guide](2026-12-25-A25-08-offline-guide.md) passed and the unsupported match stayed uncredited.

## How much depends on one file?

A25-07 asks whether omitting any one deposit would remove every file set associated with a qualifying call on a given original. We also checked whether a different verified answer for that original would remain available. We kept the timing records fixed.

| Evidence allowed | SAT inputs at risk | UNSAT inputs at risk | Total at risk | Inputs surviving every single omission | File and input pairs losing all evidence in scope |
|---|---:|---:|---:|---:|---:|
| The 220 matched timed sets | 9 | 8 | 17 | 198 | 21 |
| Including six verified alternatives | 8 | 6 | 14 | 201 | 16 |

These are distinct inputs across 45 possible omissions, one at a time. No single omission loses all 17. The leading case is D21-01, which would lose the matched timed sets for ten originals. No deposit was removed or edited.

The [independent audit](../../experiments/results/cnf-opus-dec25-early-review/audit.py) read the content of all 45 tracked files named by I22-05. A file can break a set on its own only if it holds the only copy of at least one required role. We intersected these dependencies across all sets for each original. The result matched the full list of affected sources for every A25-07 omission. Of the 220 sets, four need two files, 18 are complete in one file only and 198 are complete in either of two files.

We inspected the other complete references for those 17 originals in I22-05 and completed trials in the December 14 index. After grouping identical file sets, we checked three additional models and three additional certificates, including the required external proofs. We used the original CNF digests and the existing model and v11 certificate verifiers. The [saved results](../../experiments/results/cnf-opus-dec25-early-review/audit.json) include every alternative's role digests, locations and verifier.

| Original | Verdict | Alternate record | What survives |
|---|---|---|---|
| 02156 | SAT | Y20-18 | D21-05 supplies a checked model and input if the E21-01 K20-22 file is missing. |
| `992c071e…` | UNSAT | T19-24-R19-08 | D21-01 supplies a separate certificate, input and proof if the E21-01 K20-21 file is missing. |
| `a2e7b373…` | UNSAT | T19-24-R19-08 | The same three roles remain available in D21-01. |
| 02807 | SAT | S19-07 | A different model survives loss of the timed model. Both need the same input file. |
| 02582 | UNSAT | December 14 review | A different certificate survives loss of D21-01. Both checks need the December 14 input. |
| 02871 | SAT | S19-07 | The other model passes but depends on D21-01 as well. |

The first three inputs survive every single omission under the wider rule. The next two still depend on their respective source files. The last is a negative control for the claim that a second valid answer always protects against losing a file. No alternate answer establishes what a different call checked or how long it took. This review covers the named deposits and references for 215 timed originals. It gives no result for joint omissions or the full 312-input archive's dependence on files.

## Review corrections and coverage

The A25-07 prose table had interchanged the labels for `abd18d3c…` (SAT) and `992c071e…` (UNSAT). All three recorded calls for each original agree with the corrected verdict. We also clarified that the membership of a timed set is distinct from the availability of a separately verified answer. The pinned machine-readable counts are unchanged.

The [companion table](../../experiments/results/a25-01-auditable-table/archive_table_links.csv) supplies separate supporting fields for 02583, 02871 and 02895. Of 618 strongest-record links, five K20-13 names still lack a tracked name-to-digest mapping. These are identification gaps. All 282 qualifying links resolved. Only five of these positions recorded a clean worker exit. The other 277 have no worker return code. Their final readings cannot determine subsequent exit status.

The archive still covers 312 checked originals (169 SAT, 143 UNSAT). There are 215 historically timed originals (123 SAT, 92 UNSAT), including 199 with pooled checker readings. Thirty of the 282 qualifying positions lack files identified with their own run. Only six positions on two SAT inputs identify every witness file in the producing record. Two UNSAT answers survive only from timed-out calls. Of 41 X251 misses, 22 have no checked file (8 SAT and 14 UNSAT). The 60 AS9 successes on ten intended inputs still receive no replay credit. No new solve or timing was performed.

## Decisions

| Report | Commit | Review |
|---|---|---|
| [A25-01](2026-12-25-A25-01-auditable-table.md) | `fe7aebfc6` | Accepted the companion table. All 215 supporting links resolve and the three first-link exceptions now point to their digest fields. |
| [A25-02](2026-12-25-A25-02-record-links.md) | `4b7ab1a8b` | Accepted 613 of 618 strongest links by identity and all 282 qualifying links. Five K20-13 names remain unbound. The wrong-line and sibling-arm controls passed. |
| [A25-03](2026-12-25-A25-03-source-location.md) | `d975af6a4` | Confirmed all 71 digest locations and both arms on each of the 62 enclosing input rows. |
| [A25-04](2026-12-25-A25-04-abnormal-exit.md) | `c1f4bb60d` | Confirmed five clean exits and 277 unknown exits among the qualifying calls. The nine K20-20 final events cannot bound the exits of other runs. |
| [A25-05](2026-12-25-A25-05-storage-boundary.md) | `2808842fa` | Verified 487 matched digests in ten of the 45 tracked files. The other 35 files contain no additional copy of those digests. |
| [A25-06](2026-12-25-A25-06-single-file.md) | `13af6e42e` | Confirmed 216 complete sets in one file and four split sets. This describes the timed sets only. |
| [A25-07](2026-12-25-A25-07-missing-file.md) | `8641bf5c4` | Verified all 45 omissions. Corrected the swapped labels for abd18d3c and 992c071e. Seventeen inputs can lose all timed sets. Fourteen can also lose every answer in the expanded check. |
| [A25-08](2026-12-25-A25-08-offline-guide.md) | `4f7837501` | Both offline traces passed and the unsupported call stayed uncredited. Clarified the archive boundary and the distinction between a lost match and a lost answer. |

## Reproduction

Run from the repository root with assertions enabled. The last script reads the deposits and checks the alternative answers in temporary directories.

```sh
set -e
r=experiments/results
out=$(mktemp -d)
sh "$r/cnf-opus-dec24-noon-review/replay.sh"
for name in dec23-evening dec24-afternoon dec24-evening dec25-midnight dec25-early; do
    d="$r/cnf-opus-$name-review"
    python3 -B "$d/audit.py" > "$out/$name.json"
    cmp "$out/$name.json" "$d/audit.json"
done
```
