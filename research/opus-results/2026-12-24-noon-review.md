# December 24 at 12:00 Berlin · Which calls identify all the files we checked?

Reviewed through `188a448f9`. We replayed at least one deposited answer for **all 312 distinct input digests** (169 SAT, 143 UNSAT). The ledger previously marked two inputs as checked only during production. Their retained evidence now passes as well. This improves the evidence for the existing count. It adds no originals and supplies no new timings.

## What survives replay

The [review script](../../experiments/results/cnf-opus-dec24-noon-review/replay.sh) runs existing checkers serially. The [December 23 replay](../../experiments/results/cnf-opus-dec23-noon-review/replay.json) reproduced checks on 258 originals. The [additional checks](../../experiments/results/cnf-opus-dec24-noon-review/extra.json) repeat nine December 14 trials, seven December 16 cold runs and one model for each of 38 more inputs. After deduplication this takes the total to 300. Twelve separate [proof replays](../../experiments/results/cnf-opus-dec16-noon/proof-checks.json) brought it to 312. The proof checker rejected both a satisfiable control and a bare empty clause on every one of those twelve inputs.

Of the 312, 310 have a completed call. The other two, 02498 and 02902, have valid files recovered after timeouts. The historical ten-second selection still covers 215 originals. Among the 41 X251 misses, twelve have qualifying timings, five have other completed evidence, two have only timeout files and **22 lack checked evidence** (8 SAT, 14 UNSAT). The 60 successful AS9 timings on ten intended inputs still have no replayable original in the reviewed deposits.

## What the producing records identify

We compared the [40 individual matches](../../experiments/results/cnf-opus-dec24-noon-review/audit.json) with their own producing records. A complete match requires a digest for every witness file consumed by the checker. A certificate naming a separate proof file is insufficient unless the proof bytes are identified too. A directly checked standalone proof counts as a complete witness. Repeated calls can refer to identical files.

| Requirement | Calls | SAT originals | UNSAT originals |
|---|---:|---:|---:|
| At least one witness file identified by the producing record | 40 | 9 | 17 |
| Every witness file identified by the producing record | 33 | 9 | 15 |
| At least one file identified and the same call has qualifying timing | 12 | 2 | 2 |
| Every file identified and the same call has qualifying timing | 6 | 2 | 0 |

The 40 calls consist of twelve K20-21 calls, nine December 14 review trials, seven December 16 cold runs and twelve December 16 proof records. Six K20-21 certificates and one cold-run certificate omit a digest for their separate proof. For the cold-run input another call has a self-contained certificate. Thus seven incomplete records leave only two originals without a complete match among the 26. The other 286 originals may have valid deposited answers even when the execution record cannot identify a witness by digest.

**A concrete false match.** Three December 14 trials on 02582 identify certificate `1798322b…`. The two qualifying S19-02 rows refer through a later deposit to `2d34805d…`. Both files pass on the same input. Their parsed JSON differs in the `holes` field. A join on the original digest alone would count three originals with both complete identification and timing. Checking the actual call leaves two. The later deposit cannot establish which bytes the timed worker produced.

The [282 qualifying positions](../../experiments/results/p24-08-unknowns/unknowns.json) reduce to 262 keys when grouped by original digest, batch and comparison label. The [afternoon correction](2026-12-24-afternoon-review.md) established that T19-23 had 25 distinct producer tags. A later comparison dropped the run number. We retained the positions. None of the ambiguous keys contributes a witness match. All twelve K20-21 matches also agree by log position. The 670 R24-08 references count inventory records.

## Review decisions

All nine R24 JSON outputs reproduced byte for byte with no original scratch files. The [audit](../../experiments/results/cnf-opus-dec24-noon-review/audit.py) also compares the earlier timing and model checks to their pinned outputs. The historical host comparison remains unavailable here.

| Report | Commit | Disposition |
|---|---|---|
| [R24-01](2026-12-24-R24-01-as9-portable.md) | `ddeefcb1f` | All 680 repository fields match. An empty directory supplies no file times. |
| [R24-02](2026-12-24-R24-02-missing-files.md) | `da602dc97` | Corrected the prose count. Two intact and five missing-file cases make seven. Four invalid complete cases were rejected. All twelve absent inputs were unavailable. Both missing files and rejection gave exit 1. |
| [R24-03](2026-12-24-R24-03-deposit-portable.md) | `0865ffb92` | All 38 file references matched, including repeated uses. AJ11 certificates remain timeout evidence. |
| [R24-04](2026-12-24-R24-04-k2021-boundaries.md) | `c27f270f1` | All twelve totals equal worker CPU plus separate checker CPU. Parent work and the worker tail remain unknown. The archived writer trace corrects Q24-06. |
| [R24-05](2026-12-24-R24-05-witness-logs.md) | `de75a4873` | Accepted for the I22-05 index only. R24-08 adds the December 14 trials, taking the count outside the eight logs to 28 records on 22 originals. |
| [R24-06](2026-12-24-R24-06-ag1-models.md) | `89d94fb34` | The named records identify none of the four AG1 models. Their deletion is unproven. |
| [R24-07](2026-12-24-R24-07-as9-history.md) | `6f15bc537` | The historical manifest detects all four alterations. It cannot identify the bytes a worker read. |
| [R24-08](2026-12-24-R24-08-portable-reconcile.md) | `188a448f9` | File availability and the 312-input set reproduced. The separate checker pass above establishes actual replay. The 67 input-only and 219 remaining classifications describe a log search. Individual row attribution remains open. |

## Reproduction

From the repository root run `sh experiments/results/cnf-opus-dec24-noon-review/replay.sh`. This needs Git history and Python with assertions enabled. It writes into a new temporary directory and compares both output files to the committed copies. It performs no solving or retiming. The [next assignments](../../todo.md#s24-evidence-table) cover repeated tags and the limits of attributing files to calls.
