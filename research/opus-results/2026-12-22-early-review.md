# December 22, 2026 · 04:00 Berlin review

Reviewed main from `3d2e86205` through `ad98e86aa`. The [queue](../../todo.md) records each disposition. The [G22 index](../../experiments/results/g22-12-index/index.json) identifies the producer commits, commands and host dependencies. This review used archived evidence only.

## Count original files once

We join on the SHA-256 of the original CNF bytes. A repeated trial, a different model, a proof with a different filename or a second checker leaves the source count unchanged. The labels below come from checked evidence. The time limit is ten CPU seconds for a worker and its checker together, recorded for the same trial. Where several different trials qualify we count the input once. These trials did not follow one common selection policy.

| Evidence available in the named deposits | SAT | UNSAT | Total | In W6 | Among 41 X251 misses |
|---|---:|---:|---:|---:|---:|
| D20, K20-21, K20-22 and Y20-18 | 124 | 96 | 220 | 215 | 15 |
| Add G22-02 completed records, G22-04 and G22-11 | 125 | 130 | 255 | 216 | 16 |
| Also count evidence available here only through timeout files | 125 | 132 | 257 | 218 | 18 |

The 35 additions come from two distinct sources behind four completed calls, 29 behind 41 K20-13 certificates, and four historical X253 witnesses. Only `02894` joins W6 among those 35. Its AJ11 worker used 9.771 seconds and checking used 3.815, or 13.586 combined. This leaves the following disjoint groups among the 41 earlier misses.

| Evidence for an earlier miss | SAT | UNSAT | Total |
|---|---:|---:|---:|
| At least one recorded serial fit | 7 | 5 | 12 |
| Other completed evidence, no such fit here | 0 | 4 | 4 |
| File from a timeout only in this selection | 0 | 2 | 2 |
| No witness in this selection, using prior labels | 9 | 14 | 23 |

The four are `02298`, `02798`, `02870` and `02894`. The two are `02498` and `02902`. Six timeout records refer to three inputs, one already counted. Nothing in those files establishes completion by the deadline. The first four deposits have 502 records, 492 successes and 238 distinct complete sets of file roles and digests. All 21 later Z20-23 successes match archived sets (nine sources, 13 sets). Removing any role breaks each match. These links establish byte identity in the inventories. They cannot establish when a file became complete.

## What was recorded at execution?

G22-10 correctly describes the first qualifying record per original in the original four deposits. We also checked all 53 fitting calls. The JSON summary field `originals_with_execution_bound_trial_anywhere` counts four controls with a digest for the top-level file. Requiring every file gives **two**, both SAT controls. We retained the raw field and requested a corrected generator in H22-01.

| Digest coverage during the call | Calls | Original inputs |
|---|---:|---:|
| Entire witness (one model file) | 6 | 2 |
| Certificate JSON only, proof file named without a digest | 6 | 2 |
| Witness first hashed later | 41 | 12 |

All 16 inputs have timing records. None of the 12 W6 inputs has a complete execution-time digest. Recording checking time, observing a successful check and retaining the bytes checked at the time are separate claims.

## X253 and AJ5

The 1,248 AJ5 records on 208 inputs include 1,095 reported successes. The 234 entries previously marked wrong refer to missing labels. The 861 calls with known labels agree. Each round reports 181 common answers, two unique to one arm, one unique to the other, and 24 unresolved. The 10.002-second entry changes one overlap cell under a strict worker cutoff, leaving 184 reported answers. No checker CPU was recorded.

G22-01 preserves four source files. AJ5 itself supplied no replayable witnesses in the inventory. We verified all four **older** G22-11 bundles against the exact X253 hashes. Only the SAT model for `random3__200_0` matches an AJ5 report. That leaves 79 SAT and 104 UNSAT reports without a corresponding witness here. Three certificates settle previously unlabelled inputs among the 24 AJ5 misses, `random3__164_15`, `random3__200_22` and `random3__200_24`. Among the 21 with neither an AJ5 answer nor such a bundle, two have prior SAT labels, twelve have prior UNSAT labels and seven remain unlabelled. This is a lower bound on archived evidence. We did not have the original host scratch inventory to repeat the search. Prior witnesses give no timing credit to AJ5.

## Reproduction and limits

Run in a disposable checkout of `ad98e86aa` with this review directory copied in, or use the review commit. Producer commands that write their normal output directories should run in disposable copies.

```sh
r=experiments/results/cnf-opus-dec22-early-review
python3 "$r/audit.py" > /tmp/om-review-recount.json
diff -u "$r/audit.json" /tmp/om-review-recount.json
python3 "$r/verify_controls.py"
python3 -m experiments.claude_g22_02_unlinked_successes clone
python3 -m experiments.claude_g22_04_k2013_retention clone
python3 -m experiments.claude_g22_08_portable_subset
```

- [Independent recount](../../experiments/results/cnf-opus-dec22-early-review/audit.json) and [checks](../../experiments/results/cnf-opus-dec22-early-review/audit.py). The recount checks the archived clone logs. For a fresh replay we also ran both clone commands above in a temporary Git repository containing the original verifier tree, the two modules, D21-14 and the two deposits. All four G22-02 successes and six timeout files passed v11. Seven also passed the v4 fast checker’s JSON protocol. All 41 G22-04 certificates passed v13. All 53 recorded certificate and proof prefixes agree. No K20-14 witnesses were available.
- [Full and portable replay](../../experiments/results/cnf-opus-dec22-early-review/portable-replay.json) and [seven controls](../../experiments/results/cnf-opus-dec22-early-review/portable-controls.json). The two replays agree on 90 D20 and 200 Y20-18 records, including the missing Y20-18 file. We rehashed all 41 dependencies. The inventory splits into 29 individually required files, two pairs with identical decompressed content within each pair, and eight optional files in six groups. All four choices of one per pair reproduce the same digest with 31 files. Removing either pair or both fails. We corrected G22-03's prose. We did not repeat the entire leave-one-out sweep or establish a global minimum for other packaging methods.
- G22-05, 09 and 10 regenerated identical JSON in isolated output directories. G22-07 reproduced all 24 diagnostic outcomes including eight F21-02 misclassifications. The strict convention applies to the tested line-based tools. The independent v4 fast JSON protocol needs separate treatment. The 12 G22-12 commands and 41 path entries were present. Host-only builds remain host-dependent.
- The [X255](2026-12-22-X255-canon-shape-first.md) and [X259](2026-12-22-X259-split-gated.md) comparisons cover receipts only. X255's 270 panel entries split into 176 common, three stable candidate-only, one inconsistent and 90 neither. X259 has 147 common, three stable candidate-only, 27 stable reference-only and 93 neither. The stopped X259 W6 run has no retained partial log. For X255 W6 the reported counts are 3,470 candidate, 3,472 reference, 3,470 common and 28 neither (12 SAT, 16 UNSAT). Excluding the reference worker on `02535` at 10.014 seconds changes the reference and common counts to 3,471 and 3,469. The union stays 3,472. Individual W6 checker times and witness records are absent here. These counts receive no new verified coverage credit. X260 was in progress at the cutoff.

The next priority is a role-by-role record of timing and digest coverage that can be regenerated from a checkout. All assignments are in [H22](../../todo.md#h22-evidence-table).
