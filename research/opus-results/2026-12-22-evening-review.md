# December 22, 2026 · 20:00 Berlin review

Reviewed `2117d88db..d59a718d9`, including the twelve [K22 results](2026-12-22-K22-12-index.md). The [recount](../../experiments/results/cnf-opus-dec22-evening-review/audit.json) separates three questions. Do we have a checked answer for these exact bytes? Did a worker report completion? Can we match both CPU readings to a single call?

Run from the repository root with assertions enabled.

```sh
python3 experiments/results/cnf-opus-dec22-evening-review/audit.py > /tmp/om-evening-recount.json
cmp /tmp/om-evening-recount.json experiments/results/cnf-opus-dec22-evening-review/audit.json
```

## Two additional answers came from timed-out calls

I22-05 excluded four AJ11 timeout records covering two original inputs. K22-06 located their two complete proof packages in the [leftover archive](../../experiments/results/g22-02-unlinked-successes/leftovers.tar.gz). We matched each source to W6 by its byte digest, checked the certificate digest and embedded source digest, and ran both the v4 and v11 verifier entry points with `python -I` in separate empty directories. These entry points share code. On each original both accepted. On each swap v4 reported one failure and v11 reported a source hash mismatch.

| Original | AJ11 timeout records | Distinct certificates | Checked answer | Completed calls credited |
|---|---:|---:|---|---:|
| `02498` | 3 | 1 | UNSAT | 0 |
| `02902` | 1 | 1 | UNSAT | 0 |

The [afternoon selection](2026-12-22-afternoon-review.md) still contains 310 originals with completed records (169 SAT, 141 UNSAT), including 221 W6 originals (127 SAT, 94 UNSAT). Counting every checked answer in these deposits regardless of completion gives **312** originals (169 SAT, 143 UNSAT), including **223** W6 originals (127 SAT, 96 UNSAT). The two extra answers were previously known as timeout records. No new solve or runtime measurement enters this comparison.

| Of 41 X251 misses, by original digest | SAT | UNSAT | Total |
|---|---:|---:|---:|
| At least one recorded serial fit | 7 | 5 | 12 |
| Completed evidence without such a fit | 1 | 4 | 5 |
| Checked file only from a timeout | 0 | 2 | 2 |
| No checked file located | 8 | 14 | 22 |
| Total | 16 | 25 | 41 |

The 41 qualifying **calls** among 91 K22-05 records happen to equal the number of **inputs** in this table. Those calls cover just 12 inputs and 13 distinct combinations of source and witness digests. Only `02583` has two different fitting models. Each fit uses one completed call with a retained witness and worker plus checker CPU at most ten seconds. All 41 match [H22-01](2026-12-22-H22-01-execution-digests.md) by source, run, call, readings and witness roles. Nine receipts contain the source digest, 32 contain no digest and none contains the witness digest. The association with an archived witness relies on later inventories. A fit describes a historical pair of readings. It cannot certify the exact bytes produced within budget or the performance of one policy across all inputs.

## What the negative tests checked

The [verdict transcripts](2026-12-22-K22-01-verdict-parser.md) cover one intact copy and fifteen single omissions. Six wrappers stopped before any tests. In the ten remaining copies the old harness credited all 150 negative calls. We counted a rejection only when its output matched the protocol for that checker, the exit was 1, stderr was empty and the same checker accepted that witness on its own input in that copy.

| Response | Intact | Nine incomplete copies | Total |
|---|---:|---:|---:|
| Explicit source mismatch | 12 | 24 | 36 |
| Missing proof | 3 | 0 | 3 |
| Unavailable checker | 0 | 111 | 111 |

There are **twelve distinct swaps**. Each of three model swaps recurs in nine copies including the intact one. All nine certificate swaps give an explicit rejection only in the intact copy. The omissions add no new rejected pair. These checks cover source binding. None presents a logically invalid proof for its own correctly bound source. The [consumer trace](2026-12-22-K22-03-flag-consumers.md) found no published count requiring a change at the v30 pin.

## Replay scope and corrections

- The fresh K22-01 run reproduced the classifications, exits and stdout of all copies and all 17 stubs. The records match after removing stderr and wrapper error text. Both sets of raw captures independently pass the recount. K22-02 through 05, 08, 09 and 11 produced byte-identical JSON in isolated output directories. K22-04 indexes the nine checked trials already replayed in the afternoon.
- K22-06 matched all 686 reported textual hits in the 47 named files. We checked both complete pairs independently. This review did not repeat the full text search for absent witnesses. For K22-07 the repeated whole-payload digest scan reproduced all 682 records. Only the count of nonsplit files changed (101,134 to 101,139). Of 601 declarations, nine resolve to six originals and 592 lack source bytes in the search. Another 81 records have no declaration. Of 371 declared source digests, 365 remain unlocated. Seven located December 13 witnesses still lack sources. A single adjacent proof was located among the 116 RUP declarations.
- K22-08 reproduced the 19 resolver fixtures and retained the nine real tar references. Only three of the nine have independent manifest bindings. K22-09 verified the 48 parts of 14 streams, including 1,992,924,334 compressed and 27,503,861,760 expanded bytes. SQLite headers and row samples do not establish the absence of a digest across page boundaries or in other encodings.
- K22-10 reproduced the 16 perturbations. Applying its comparison to the reviewer's previously retained isolated outputs gave equality after normalisation for I22-03. For I22-11, seven fields normalised and **21 remained indeterminate** at truncation boundaries. The producer's equal verdict applies to its own pair. Adding an empty array, or replacing that array with an empty object, compared equal on copies of both reports. The scalar walk misses empty containers.
- Two further in-memory checks bound the accepted scope. K22-01 treats an unknown checker kind with the model's success output as a model acceptance. With witness maps cleared on `02401`, K22-05 still reported a fit. The actual transcripts contain only the two known kinds, and every recorded fit has a witness. The independent recount requires both conditions.
- K22-11 reconciled 978 panel receipts. No row directly binds the input digest. Of 270 inferred keys, 36 have a named argument, 144 have elided arguments and 90 rely on paths in code. The conflict test leaves 269 resolved. Omitting the X202 or X246 manifest leaves 252 or 180 respectively. K22-12 reproduced from a fresh clone at `d59a718d9` with 102 paths present. Its own commit history advances after the index is saved.

The [queue](../../todo.md#l22-evidence-table) prioritises receipt provenance and incomplete-record controls. These findings concern archival evidence and leave general SAT complexity open.
