# December 25 morning review of the 312 archived answers

Reviewed through `dfbff5f4e` at 08:00 Berlin. We reproduced the eight B25 outputs byte for byte in a temporary directory. B25-03 traced the file reads using recorded checker responses. We separately ran the [full replay](../../experiments/results/cnf-opus-dec24-noon-review/replay.sh) with the actual checkers, then reproduced the five follow-up audits below. The positive and negative checks passed. The [offline guide](2026-12-25-B25-08-offline-guide.md) still reproduces its path report after the prose corrections.

## How many answers depend on one deposit?

We considered the 45 deposits one at a time. The table counts each original once, even when either of two omissions would remove all its evidence. A surviving answer requires every role of at least one previously accepted set, with the same uncompressed bytes available elsewhere in the 45 deposits.

| Historical timing | Verdict | Originals | Lose every answer at least once | Retain an answer in every scenario |
|---|---|---:|---:|---:|
| Qualifying | SAT | 123 | 8 | 115 |
| Qualifying | UNSAT | 92 | 6 | 86 |
| Other | SAT | 46 | 44 | 2 |
| Other | UNSAT | 51 | 47 | 4 |
| Total | Both | 312 | 105 | 207 |

The worst single loss is **37 SAT originals** from the December 16 noon paired archive. Losing the G22-04 K20-13 bundle removes the evidence for **29 UNSAT originals**. Of the 105 affected originals, 94 depend on one critical file and 11 on either of two. This gives 116 file and input pairs. Of the 45 files, 32 can remove the last answer. A further file can remove a timed set while leaving an alternate answer.

The [independent audit](../../experiments/results/cnf-opus-dec25-morning-review/audit.py) starts from the saved verdicts and file digests. The 324 checks give 316 distinct sets. Combining them with 220 timed sets and six alternate sets gives 326 after removing duplicates. For each set we list the sole holder of each role with only one copy. Intersecting those lists across the sets for one original gives the files whose loss removes every answer. We compared all four measures in B25-07 for each original and each deposit. The [results](../../experiments/results/cnf-opus-dec25-morning-review/audit.json) include the role breakdown and all 80 digests whose duplicate paths occur within a single file.

### Corrections to B25-07

* Three of the twelve bare RUP cases have independent copies of both roles. Two more have additional input copies only. Seven depend on both loose files. This corrects the earlier claim that five survive any one omission.
* Of the eleven originals vulnerable to either of two omissions, nine use two loose files. For 02401 and 02798 the witness is in the D21-01 archive.
* The 105 figure is the union across scenarios. No individual loss exceeds 37. The archived counts were correct.

## Scope of the checks

The comparison concerns file availability. We ran verification on the intact evidence and on the B25 examples and controls. We did not rerun every verifier after each simulated omission. All files remain in place. Copies within one repository provide no guarantee against loss of the repository.

The 312 checked originals include 169 SAT and 143 UNSAT. The 215 with qualifying historical times include 123 SAT and 92 UNSAT. A check of a later file cannot establish which process produced it. Of 282 qualifying positions, 30 still lack matching evidence from their own runs. Five retain a clean exit and 277 lack an exit code. The pooled checker readings cannot establish individual costs.

Of the 41 X251 misses, 12 have qualifying timings, five have other completed answers, two have certificates from timeout runs and 22 remain unchecked (8 SAT and 14 UNSAT). AS9's 60 recorded successes and 12 timeouts on ten inputs still lack original digests. No coverage, budget or general complexity claim changes. The next priority is a separate lookup for the 14 unlisted paths used by six originals.

## Reviewed reports

| Report | Commit | Verification |
|---|---|---|
| [B25-01](2026-12-25-B25-01-alternates.md) | `f224b6ad1` | Five of eight omission and alternative combinations passed. Three lacked bytes. Three inputs retain an answer under every single omission. |
| [B25-02](2026-12-25-B25-02-labels.md) | `c1896f203` | The 34 verdict cells and 14 counts passed. Both swapped-label controls caught the wrong cells despite matching totals. |
| [B25-03](2026-12-25-B25-03-replay-inventory.md) | `327573196` | Confirmed 324 checks on 312 inputs. The 714 reads use 694 digests. Of these, 545 occur at multiple paths but only 465 occur in multiple deposits. |
| [B25-04](2026-12-25-B25-04-short-names.md) | `6aa7be6d9` | Four names agree with pre-run metadata and one has only a later filename. All five execution links remain unconfirmed. |
| [B25-05](2026-12-25-B25-05-timeout-only.md) | `233dcc309` | 02498 and 02902 passed verification. Both damaged copies failed and missing files prevented checking. Neither answer earns time credit. |
| [B25-06](2026-12-25-B25-06-clock-scope.md) | `8cf18dbae` | The 277 records without exit codes retain CPU readings through the final event. The 199 pooled checker readings stay separate from the 78 serial readings. |
| [B25-07](2026-12-25-B25-07-wider-omissions.md) | `5bb68cb3f` | Verified each omission. The largest loss is 37, with 105 distinct originals affected overall. Corrected the prose for three protected bare proofs and two witnesses stored in an archive. |
| [B25-08](2026-12-25-B25-08-offline-guide.md) | `dfbff5f4e` | Verified all guide links, commands and digests, including both negative controls. Clarified the maximum and the union of losses. The path test still matches byte for byte. |

## Reproduction

Run with assertions enabled at the repository root. The [guide](2026-12-25-B25-08-offline-guide.md) lists the B25 commands and expected output digests.

```sh
set -e
r=experiments/results
out=$(mktemp -d)
sh "$r/cnf-opus-dec24-noon-review/replay.sh"
for name in dec23-evening dec24-afternoon dec24-evening dec25-midnight dec25-early dec25-morning; do
    d="$r/cnf-opus-$name-review"
    python3 -B "$d/audit.py" > "$out/$name.json"
    cmp "$out/$name.json" "$d/audit.json"
    echo "$name reproduced"
done
```
