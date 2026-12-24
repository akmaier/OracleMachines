# December 24 evening review of archived inputs and calls

Reviewed through `d6fe7a9e0`. All eight T24 outputs reproduced byte for byte. We reran the [312-input replay](../../experiments/results/cnf-opus-dec24-noon-review/replay.sh), the [252 file checks](../../experiments/results/cnf-opus-dec23-evening-review/audit.py) and the [282-position comparison](../../experiments/results/cnf-opus-dec24-afternoon-review/audit.py). All matched the saved outputs. We did no new solving or timing.

## A digest on a slower call

T24-08 identified five input digests inside `exit.last_event.sha256` on qualifying K20-20 rows. Three SAT inputs (02583, 02871 and 02895) previously relied on driver checks against an input table. The other two already had a producing row with the digest.

We extended the [check](../../experiments/results/cnf-opus-dec24-evening-review/audit.json) to all 480 log positions. The [38 K20-20 records](../../experiments/results/k20-20-exit-records/runs.jsonl) include 29 deadlines without a final digest, five qualifying SAT calls and four completed UNSAT calls above ten CPU seconds. All nine final events agree with the W6 original digests. Two slower calls on 02582 leave the stronger witness evidence for that input intact. The other two change the inventory for 02830.

| Original 02830 | Lines | Worker plus checker CPU seconds | Source evidence |
|---|---|---|---|
| K20-20 | 21, 22 | 11.275, 11.708 | Digest in each final event |
| S19-02 | 21–23 | 8.547, 9.263, 9.644 | Driver checks the table before launch |

The three qualifying [S19-02 calls](../../experiments/results/s19-02-quiet/runs.jsonl) do not inherit the K20-20 digest. The earlier label for 02830 describes its qualifying calls correctly. It understates what the entire archive records.

## The two ways of counting input evidence

The first table uses the [afternoon inventory](2026-12-24-afternoon-review.md) and adds all nine K20-20 events. Witness identification takes precedence over input identification. The right column selects originals with a qualifying call and still allows evidence from any call. Each cell gives SAT / UNSAT.

| Strongest recorded evidence | All 312 | Timed subset of 215 |
|---|---:|---:|
| All witness files identified by producing record | 9 / 15 | 2 / 1 |
| Some witness files identified | 0 / 2 | 0 / 2 |
| Input digest in producing row | 44 / 26 | 6 / 1 |
| Input digest in header only | 0 / 1 | 0 / 0 |
| Driver checks table before launch | 1 / 9 | 1 / 3 |
| Table only in driver record | 115 / 85 | 114 / 85 |
| Short label | 0 / 5 | 0 / 0 |
| **Total** | **169 / 143** | **123 / 92** |

Counting input evidence from **qualifying calls alone** gives a different breakdown. Fourteen rows on six SAT inputs carry their own input digest. Pre-launch checks cover another ten originals (3 SAT, 7 UNSAT). On 199 others (114 SAT, 85 UNSAT), the K20-22 worker included the correct source digest in the retained witness. The inventory measured those files later. The driver selected them by id and pooled the checker CPU readings. All 25 path-only rows have stronger evidence from another qualifying call on the same input.

## What was replayed

The [December 21 independent checks](../../experiments/results/e21-02-timer-validate/run.json) match 212 K20 references on 204 inputs by batch, call, source and witness digest. The subsequent crosswalk omitted this check. On 202 originals another replay already supported the label. Restoring it corrects the December 22 labels for 02780 (UNSAT) and `abd18d3ca409479a` (SAT). The noon replay already included both. The unverified control 02186 stays outside the 312.

The 252 matching calls reference 220 distinct complete file sets. Of these, 206 occur once. The other 14 occur in 46 positions. Counting one position per file set drops 32 references. The calls have separate records and there is no evidence of saved work. Another 30 calls have no indexed witness from their own run. Only six qualifying positions on two SAT inputs have complete witness digests in their producing records.

**Remaining limits.** Two of the 143 checked UNSAT originals have files only from timed-out calls. Of the 41 X251 misses, twelve have qualifying timings, five have other completed evidence, two have timeout files and 22 lack checked files (8 SAT and 14 UNSAT). AS9's 60 recorded successes on ten intended inputs still receive no replay credit. No result here changes the measured union or establishes a general coverage bound.

## Decisions

| Report | Commit | Review |
|---|---|---|
| [T24-01](2026-12-24-T24-01-key-loss.md) | `26aa60e49` | Confirmed where the lookup loses run numbers. All 282 log positions remain distinct. |
| [T24-02](2026-12-24-T24-02-positions-table.md) | `f96a0063b` | Accepted the reversible table and its controls. A batch and producer tag identify each position. |
| [T24-03](2026-12-24-T24-03-unsupported-joins.md) | `0b0ea8de6` | Accepted 20 separate cross-batch records on five inputs. All 30 disputed positions still lack their own file match. Independence of the retained bytes remains unproved. |
| [T24-04](2026-12-24-T24-04-w6-scope.md) | `1afb18393` | Accepted the driver and worker distinction. All 199 K20-22 deposits carry the correct input digest. Their later measurement leaves the execution-time witness identity open. |
| [T24-05](2026-12-24-T24-05-replay-omission.md) | `5ec542235` | Confirmed 212 omitted replay references on 204 inputs. Restoring those checks corrects two historical labels, with no change to the current replay total. |
| [T24-06](2026-12-24-T24-06-twelve-refs.md) | `4bbc80b3e` | Confirmed the twelve driver checks, including four qualifying positions on three originals. Another call already gives stronger input evidence for each. |
| [T24-07](2026-12-24-T24-07-digest-limits.md) | `6d7875d95` | Accepted 220 file sets for 252 calls. Corrected the prose to distinguish 46 positions in shared sets from 32 excess references. No demonstrated work savings. |
| [T24-08](2026-12-24-T24-08-position-provenance.md) | `d6fe7a9e0` | Accepted the 282-position analysis. Extended the inventory to over-budget final events. Input 02830 raises the archive row count to 70. Its three qualifying calls still rely on a table check. |

## Reproduction

Run from the repository root with Python assertions enabled. The last comparison checks the additional evidence against the saved review. The earlier checks take several minutes.

```sh
set -e
r=experiments/results
out=$(mktemp -d)
sh "$r/cnf-opus-dec24-noon-review/replay.sh"
for name in dec23-evening dec24-afternoon dec24-evening; do
    d="$r/cnf-opus-$name-review"
    python3 -B "$d/audit.py" > "$out/$name.json"
    cmp "$out/$name.json" "$d/audit.json"
done
```
