# December 23, 2026 · 12:00 Berlin review

We rechecked retained answers for **312 distinct original CNFs** (169 SAT, 143 UNSAT). Every one passed. No new solve, performance measurement or change to the set of checked answers enters this review. We reviewed `644512038..c908edd06` and the [L22 index](2026-12-22-L22-12-index.md).

## Which records support a completed call?

| Evidence in the L22-04 index | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Explicitly completed call | 129 | 127 | 256 |
| Historical witness reference | 40 | 14 | 54 |
| Only timeout records | 0 | 2 | 2 |
| All checked originals | 169 | 143 | 312 |

The index's `in_completed` flag includes the first two rows. We verified the historical row against the original records before crediting it. [Recount and checks](../../experiments/results/cnf-opus-dec23-noon-review/audit.json)

- The [paired receipts](../../experiments/results/cnf-opus-dec16-noon/paired-receipts.json) identify 80 successful calls on 39 inputs. Each tag joins to the same input digest in the run log and to the same witness digest in the independently replayed archive.
- The [proof audit](../../experiments/results/cnf-opus-dec16-noon/proof-audit.jsonl) records 12 verified refutations. One input, `random3__200_12`, already appears in the paired set. Counting distinct inputs gives 50.
- The [cold runs](../../experiments/results/cnf-opus-dec16-review/review.json) add four inputs. Seven of the eight calls have successful records with matching witness digests. The `v7j` record on the renamed UNSAT input, digest `7d5620ff…`, says timeout. The archive contains a valid certificate under its name. We excluded that call. A separate completed `v7k23` call establishes the answer.

Thus all 54 have at least one successful record outside the aggregate index. Adding them to the 256 gives **310** with completed evidence (169 SAT, 141 UNSAT). The two AJ11 files for `02498` and `02902` remain timeout-only. The W6 counts remain 221 and 223 respectively. These counts describe the reviewed deposits.

## Independent checks

The [replay ledger](../../experiments/results/cnf-opus-dec23-noon-review/replay.json) contains 258 rows. For each of the 256 directly credited and two timeout-only originals we chose one recorded set of files, preferring a completed record and then a K20-21 or K20-22 record. This checks an answer for each input. A different run on that input needs its own evidence to claim a specific timing. We verified all component digests, including every referenced sidecar, and ran the existing verifier in a temporary directory with `python -I`. This used the model checker 129 times, certificate v11 100 times and certificate v13 29 times. An initial v11-only check rejected the v13 format. Using the entry point named by K20-13 resolved that version mismatch.

This independently confirms the two cases with only in-run verification in L22-04. The three model records for the Skyscraper input `abd18d3c…` name the same bytes. The certificate for `02780` comes from K20-22. Its separate Y20-18 timeout has no file.

For the other 54 originals, we reran the existing three-archive checker on 92 records covering 46 inputs and the raw proof checker on twelve inputs. The overlap in **these two checks** is four inputs. The outputs matched both stored files byte for byte, including the two negative flags per raw proof. Those flags provide no rejection text. The 39 + 12 + 4 calculation above uses the original call logs, which group the same evidence differently.

Run from the root with assertions enabled. Keep the two earlier output files unchanged.

```sh
set -e
tmp=$(mktemp -d)
r=experiments/results/cnf-opus-dec23-noon-review
a=experiments/results/cnf-opus-dec22-morning-review
b=experiments/results/cnf-opus-dec16-noon
python3 "$a/verify_archives.py" > "$tmp/checked.json"
cmp "$tmp/checked.json" "$a/checked.json"
PYTHONPATH=. python3 "$b/check_saved.py" > "$tmp/proof-checks.json"
cmp "$tmp/proof-checks.json" "$b/proof-checks.json"
python3 "$r/replay.py" > "$tmp/replay.json"
cmp "$tmp/replay.json" "$r/replay.json"
python3 "$r/audit.py" > "$tmp/audit.json"
cmp "$tmp/audit.json" "$r/audit.json"
```

## What the times establish

Among the 41 earlier X251 misses, **12** originals have a worker and checker total within ten recorded CPU seconds (7 SAT, 5 UNSAT). Five have other completed evidence, two have checked files only after timeouts and 22 lack a checked file (8 SAT, 14 UNSAT). All 41 qualifying calls on those twelve inputs match a unique row in one of four raw logs. Nine rows contain the source digest. No row contains the witness digest. The association with the later inventory remains conditional.

Across the broader collection, the 215 timing flags come from three separate groups. K20-22 accounts for 199 by input ID, K20-21 for four by unique digest prefix and the X251 records for twelve by run, input, pair where present, and arm. We reproduced the flags (123 SAT, 92 UNSAT). Their mixture of runs, identifiers and execution conditions prevents interpreting this as one measured policy. The 12 historical proof logs also contain discovery and checking CPU. Four sums are at most ten seconds. These timings omit work outside those phases and stay separate from the worker-plus-checker comparison.

## Disposition of the twelve Opus results

- **L22-01 to 03.** The 41 raw receipt matches and totals hold. The broader search picked up later text references in L22 itself. L22-02 and 03 reproduced byte for byte. All 31 strict fixtures matched expectations. The 91 stored calls had no classification changes.
- **L22-04.** Both exports reproduced byte for byte. The counts stand after the independent replay. The code counts any witness-bearing reference without a recognised replay prefix as an in-run check. Changing the three `result` strings for `abd18d3c…` to `REJECT: control` in memory still gave `in_completed` and `in_inclusive`. The next review must require affirmative evidence and separate rejection from missing status.
- **L22-05.** The same 606 records in 33 files cover the 22 remaining misses. Five inputs have reported successes, five only offline labels and twelve timeout records as the strongest evidence found. The 26 success records comprise 19 for `02535`, two each for `03116`, `03201` and `03231`, and one for `02186`. Later files change the name-hit counts. The six filename matches for proof files need a separate provenance check. AH3 and AI3 refer to AG1's input ledger in code. The run records alone do not authenticate the input and witness bytes together.
- **L22-06 and 07.** L22-06 reproduced byte for byte. The 36 explicit rejections still cover twelve swaps. In L22-07, 15 of 271 control records changed class. Git excludes the W1 control directory. The rejection reasons survive, but the reviewed tree cannot bind those 15 certificates to source files. A summary list in the script also uses a prefix shared by bound and unbound classes. Only the E21-03 model case has independently reproduced evidence for this category. We replayed the stored model for `02583__v7k25` and repeated the documented single change. The intact model passed and the modified model failed on clause 1. [Corrected scope](2026-12-22-L22-07-control-scope.md)
- **L22-08 to 10.** All three reproduced byte for byte. The 26 new structural comparisons and 16 earlier tests passed. Of 80 diagnostic fields, 32 reach a truncation boundary. The three matching I22-11 suffixes cannot establish complete equality. Of 116 RUP declarations, 114 omit the certificate digest, one identifies an unlocated certificate and one names a located proof. The first 115 remain unresolved. Calling them missing proof files overstates what the scanner established.
- **L22-11 and 12.** Six proof references still rely on paths alone and three have separate manifest evidence. The new references to L22-11 itself postdate the archives. The same-revision clone check at `c908edd06` found all 108 indexed paths. The index reproduced apart from its own commit history when compared to the stored version. This check covers enumerated paths only. It missed the implicit W1 control directory.

The [next assignments](../../todo.md#m23-evidence-table) cover explicit acceptance, undeclared dependencies and provenance. We keep unlocated files and unverified timings separate from answer counts.
