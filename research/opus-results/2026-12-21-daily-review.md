# December 21 review of recoverable evidence and checker time

Reviewed `main` through `c8608a337`. The [queue](../../todo.md#d21-evidence-table) lists the next handoffs. This review covers the D20 series and the related timing and archive records. The remaining experimental handoffs retain their previous status.

## What another checkout can verify

The producer reported 90 accepted entries using a local archive. Its `archive/d20-01/objects` directory is absent here. Passing an empty directory to the updated reader produces zero accepted entries and unavailable controls. That test misses copies already committed under other names.

We rebuilt the [index](../../experiments/results/d20-05-replay-index/index.json), then supplied only byte-for-byte matches from older tracked deposits. We hashed decompressed contents before use. The [replay record](../../experiments/results/cnf-opus-dec21-review/replayed.json) lists the ten recovered objects, the 42 still needed, and every recovered run and tag. Of 53 indexed digests, 52 occur in a replay unit. The empty certificate digest is unused.

| Run | Indexed | Recorded successes | Entries replayed | Replayed successes |
|---|---:|---:|---:|---:|
| D17-01 | 8 | 8 | 8 | 8 |
| D17-02 | 9 | 7 | 2 | 2 |
| R19-01 | 9 | 9 | 0 | 0 |
| R19-02 | 9 | 5 | 8 | 4 |
| S19-02 | 36 | 33 | 4 | 4 |
| S19-07 | 8 | 8 | 3 | 3 |
| T19-24 repeat of S19-07 | 8 | 8 | 3 | 3 |
| T19-24 repeat of R19-08 | 3 | 3 | 0 | 0 |
| **Total** | **90** | **81** | **28** | **24** |

Four R19-02 timeouts on 02870 left complete files. The remaining five indexed timeouts came from D17-02 and S19-02. None gains retrospective credit. Of 62 inaccessible entries, 57 were recorded successes. The 32 cache keys describe 30 distinct checker inputs after we treat a tracked CNF and an archived copy of the same CNF identically. The 28 replayed entries reduce to four sets of input and witness bytes on **three original CNFs**. Input 02807 has two SAT models, 02903 one SAT model and 02870 one UNSAT certificate.

A swapped source failed its CNF hash check. An all-false assignment falsified clause 1. Altering a stored object failed the digest check before verification. The two original controls need unavailable files. The producer's missing sidecar caused a file exception, which tests error handling and cannot establish logical rejection.

## Which budget claims survive?

K20-22 (`e990a4ff9`) subtracts two process-wide `RUSAGE_CHILDREN` readings around a subprocess. Three parent threads can wait for children concurrently. L20-24 (`304e0733f`) calls this helper via the dispatcher. L20-25 (`a99af721c`) reuses the L20-24 run body and L20-26 (`adc857d8b`) uses the same dispatcher in a thread pool.

The [control](../../experiments/results/cnf-opus-dec21-review/timer.json) ran an inert placeholder through the original helper. In isolation it reported 0.031 CPU seconds itself and the helper charged 0.037. When a sibling consumed 0.600 seconds and its parent waited for it inside the interval, the placeholder reported 0.033 and the helper charged 0.640. Repeating the test gave 0.035 and 0.639. This demonstrates interference. We cannot identify the affected historical calls or infer their correct times by subtracting a constant.

**Withdraw the exact ten-second counts** of 199 for K20-22, 3,427 for L20-24 and 3,407 for L20-25. They reproduce as arithmetic on the logged fields. They cannot establish the exact number fitting worker plus independent checking. This also applies to the reported checker extremes on 02222 and 02630. No original timing field was edited.

K20-22 recorded a success for each of the 200 sampled IDs (115 SAT, 85 UNSAT), including 02780. It recorded nine timeouts in its separate R19-01 repeat. This leaves Y20-18 at 199 recorded successes. Neither the sample nor the targeted W20 call establishes recovery on the 41 historical misses. No combined time can be assigned to the original 02780 timeout.

## How large was the union?

The [recount](../../experiments/results/cnf-opus-dec21-review/counts.json) joins W6 on original ID and truth. X238 and X251 agree on all 3,500 unique CNF hashes. The newer receipts omit per-call source hashes. We checked their reported answers and checker status strings. Their individual witnesses were unavailable in this review.

| Record | SAT of 1,949 | UNSAT of 1,551 | Total | Misses SAT / UNSAT |
|---|---:|---:|---:|---:|
| X238 v7k18a | 1,939 | 1,533 | 3,472 | 10 / 18 |
| L20-24 v7k54 | 1,931 | 1,516 | 3,447 | 18 / 35 |
| L20-25 v7k55 | 1,931 | 1,524 | 3,455 | 18 / 27 |
| Union of these three records | 1,939 | 1,533 | **3,472** | **10 / 18** |

Relative to v7k54, v7k55 adds one SAT and nine UNSAT IDs and loses one of each. Both sets are contained in X238. These are unpaired historical runs. The selected 27-source comparison records 30 of 81 calls for v7k55 and 43 of 81 for v7k23. Eleven sources (six SAT, five UNSAT) have no success on either arm. Only v7k23 succeeded at least twice with the other arm always missing on 02296, 02503 and 02830. The sample was selected after observing losses. Neither timing attribution nor a population effect follows.

The **different** denominator of 41 X251 misses comprises 16 SAT and 25 UNSAT. Both new full runs miss all 41. AG1 records 15 and X238 records 13, with 11 in common. X238 alone adds 02403 and 02535, without independent checker receipts. The retrospective union is 17 (nine SAT and eight UNSAT), leaving 24 (seven SAT and 17 UNSAT). Neither union estimates what a single fixed-budget procedure decides. No additional original received new budget credit.

## Disposition of D20

The [manifest](../../experiments/results/d20-14-review-manifest/manifest.json) maps the 15 assignments to commands and files. All listed paths exist at the reviewed revision.

| Work and commits | Accepted scope or correction |
|---|---|
| D20-01 `97c43c1b5`, D20-02 `03f931b91`, D20-03 `aa7260601`, D20-04 `d7b8d101e` and `ce74978bd` | Inventory and receipt links. All eight D17-01 entries replay. The 02870 repeats separate four over-budget successes from four timeouts. The 02401 witness and the files for all nine R19-01 calls still need a deposit. |
| D20-05 `563573fae` and `0fb3df3af`, D20-12 `fbd3325c8`, L20-23 `d8e941558` | Index and missing-input handling reproduced. The producer's full replay and compressed size remain unverified here. The former zero-replay conclusion is limited to an empty object directory. |
| D20-06 `001cea91d` and `d7806f850`, D20-07 `aa88071da`, D20-08 `88cb25b75` | Matched 43 ledger rows including two controls. The 38 attempts per run yield 5 and 27 recorded fits on 5 and 11 originals respectively (5 SAT, then 6 SAT and 5 UNSAT). Of 36 missing final events, 28 and 2 were counted by imputation, including 21 and 1 with zero checker cost. Exclude all imputations. Logs cannot distinguish causes. |
| D20-09 `ab5c2e9b2` | Corrected to **13** staged successes (ten v67 and three cdcl), **20** without stages. The table included over-budget 02298. The time before the deciding route was the largest component in seven of 13 rows. |
| D20-10 `650cd2768` | Both S19-07 files have eight successes in 20 calls. R19-08 records two then three in four. The reported overwritten files cannot identify the original witnesses. |
| D20-11 `2dbce4c62`, D20-13 `3c443f19c`, D20-14 `d527ca8a9` and `02ba3e539` | The 24 V20 entries point to 73 distinct tracked file or directory paths. All 236 explicit December 19–20 dated result paths in the reviewed queue resolve. Local scratch retention and older queue totals are snapshot claims. |
| D20-15 `17370c1d9` | Matched the 200 original and ten targeted receipts. The producer lists 199 retained Y20-18 witnesses and no retained targeted witnesses. Original checker times are missing. |

## Reproduce from the repository root

```sh
r=experiments/results/cnf-opus-dec21-review
python3 "$r/recount.py" | diff -u "$r/counts.json" -
python3 "$r/verify_saved.py" | diff -u "$r/replayed.json" -
python3 "$r/check_timer.py"
```

The first two outputs are deterministic. The last checks for interference with tolerances, so timings vary. No solver search is run. The next priority is to recover the 42 missing objects from the producer's archive and verify them from a clean checkout.
