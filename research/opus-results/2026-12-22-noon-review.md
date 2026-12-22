# December 22, 2026 · Noon Berlin review

Reviewed the 26 incoming commits after `ada720a63` through `bfdac4e48`. The [I22 index](../../experiments/results/i22-12-index/index.json) contains the producer commands. The [review script](../../experiments/results/cnf-opus-dec22-noon-review/audit.py) independently counts stored records and checks file bytes. Run from a checkout with assertions enabled.

```sh
python3 experiments/results/cnf-opus-dec22-noon-review/audit.py | cmp - experiments/results/cnf-opus-dec22-noon-review/audit.json
```

## Three differences within X260, zero additions to the historical union

The first X260 comparison recorded three inputs for which only the candidate reported success. These three kept the same outcome on both repeats. Each had already appeared as a candidate success in the first comparisons of both X255 and X259.

The first rows reproduce as follows. Applying a strict ten-second worker cutoff gives the same cells on these panel rows.

| Ledger | Both | Candidate only | Reference only | Neither | Extra rows |
|---|---:|---:|---:|---:|---:|
| X255 grid | 52 | 2 | 0 | 36 | 4 |
| X255 full | 176 | 4 | 0 | 90 | 8 |
| X259 | 147 | 3 | 27 | 93 | 60 |
| X260 | 174 | 3 | 0 | 93 | 6 |

[I22-08](2026-12-22-I22-08-x260-panel-identity.md) links 270 panel keys to distinct original digests via the manifests and the historical harness. The receipts themselves omit digests. Both matching X243 manifests agree on all 18 digests. X246's labels come from the harness. We checked all selected manifests against the key map. The panel hashes are disjoint from W6 and the 305 checked inputs.

[I22-09](2026-12-22-I22-09-repeat-audit.md) correctly counts 978 comparisons. Its claim of no candidate overlap fails. Both X255 logs use `v7k22c` on the same 90 grid inputs. All 94 corresponding candidate outcomes agree, including four selective repeats. Worker CPU differs on 57 rows. The reference differs in status on one repeat. Keep every observation, but count **810 distinct candidate and input pairs in 900 first rows**. Exactly 39 discordant first rows across 32 inputs received two follow-ups each. The 861 concordant first rows received none within their respective ledgers.

| X260 candidate-only input | Reference successes across all records | At most 10 worker seconds |
|---|---:|---:|
| `x195:wphp__bubble_2_80` | 0/9 | 0/9 |
| `x215:wphp__commander_3_52` | 1/7 | 1/7 |
| `x246:bubble_2_80` | 3/12 | 1/12 |

The last row includes 9.981, 10.019 and 10.031 seconds. The [recount](../../experiments/results/cnf-opus-dec22-noon-review/audit.json) also records a reference change on `x211:wphp__totalizer_3_88` outside this trio.

Pooling any reported success within ten worker seconds across all first rows gives 58/60 SAT and 122/210 UNSAT, leaving 2 SAT and 88 UNSAT. Selective repetition adds one reference input (176 to 177) but leaves the union at 180. Taken together these logs provide multiple opportunities per input, without separate checker times or retained panel witnesses in the selection. They cannot establish a single policy's ten-second coverage or an independent repeat rate.

## What the archive checks establish

- **I22-01, 02, 04.** The 208-row X253 table and recovered format ledger reproduced. All 92 bundle checks and twelve raw proof checks succeeded again. The 104 records cover 54 original inputs (40 SAT and 14 UNSAT), 65 distinct sets of file roles and digests, and 15 distinct proof byte sequences. All four ledger tampering tests detected the change. A swapped filename changes attribution even when the set of bytes is unchanged.
- **I22-03.** The 30-file copy reproduced the direct checker output. Twelve positives passed. The checker rejected twelve satisfiable subsets and twelve bare empty proofs. All eleven perturbations gave the expected result, including acceptance after recompression. Three missing-file diagnostics differed only in temporary paths.
- **I22-05 and 10.** The independent recount verified all 1,275 listed locations by digest, including 1,242 members of twelve archives and 33 individual files. It decompressed individual gzip files even where the optional `(gzip)` suffix was missing. The 661 references use 723 distinct content digests, 544 in multiple locations. Of 285 prior completed role sets and 65 X253 role sets, four overlap. The resulting 346 distinct completed sets cover **305 original CNFs** (164 SAT, 141 UNSAT). Two timeout-only sets and one source-only set are excluded. Six completed sets also occur on timeout records. A separate success supports each of those six.
- **I22-06.** Of 184 AJ5 reports, 44 have independently checked answers. Another ten checked answers concern AJ5 misses. The remaining 140 reports (40 SAT, 100 UNSAT) carry 837 replay strings and no checker CPU readings. Only two have source bytes in the search results. Fourteen other inputs (2 prior SAT, 12 prior UNSAT) have neither an AJ5 report nor a checked witness here. These are limits of the selected records.
- **I22-07.** All 34 scanner fixture classifications reproduced, including six silent skips. The file inventory rose from 101,066 to 101,084 at the reviewed revision. The four exposure categories stayed empty. With the same five tar members, `resolve_sidecar` selected `b/w.rup` for hash seeds 0, 2 and 5, and `a/w.rup` for seeds 1, 3 and 4. The resolver iterates a set and takes its first basename match. This ambiguity belongs to the archive scanner. All three X253 archives have flat, unique member names, and all nine proof references matched their digests. The search did not rule out uppercase digests or arbitrary untested layouts.
- **I22-11.** The complete 15-file command succeeded. Omitting one file at a time caused ten import failures and five missing inputs. Outcome classes and affected input IDs reproduced despite differences in interpreter diagnostics. Positive tests matter because a broken checker can also fail every negative control.
- **I22-12.** At `bfdac4e48` the clone check located all 84 paths and reproduced the index. The checked-in index's own commit list necessarily lags. The reviewed index describes the pre-review queue.

## Timed evidence

The X255 and X260 W6 ledgers cover the same 3,500 digests. With a strict worker cutoff the reported first-row unions are 3,472 (1,937 SAT, 1,535 UNSAT) and 3,474 (1,939 SAT, 1,535 UNSAT). Reference outcomes changed on `02403` and `02871`. X255's `02535` reference took 10.014 seconds. The stopped X259 W6 run remains unavailable.

The reviewed archive includes 216 W6 inputs (122 SAT and 94 UNSAT). No new checker time was recovered. Of the 41 X251 misses, the [earlier serial check](../../experiments/results/cnf-opus-dec22-morning-review/audit.json) still supports twelve within ten seconds (7 SAT, 5 UNSAT). The other 29 lack that evidence. The [queue](../../todo.md#j22-evidence-table) prioritizes fixing the repeat flag and the scanner ambiguity.
