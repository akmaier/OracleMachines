# December 26 at 04:00 Berlin · Restoring the serial records

We reviewed G26-01 through G26-08 at `2180f1269`. We reran all eight modules with output directed to a temporary directory. All 15 outputs matched the submitted files byte for byte. The [independent audit](../../experiments/results/cnf-opus-dec26-early-review/audit.py) reruns the [midnight audit](2026-12-26-midnight-review.md), including the inventory of decoded members across all 45 files. It reconciles the submitted tables with the selected evidence, receipts and qualifying records.

## What we recovered

We restored the evidence of all 16 originals with serial checker readings and ran the pinned verifiers. Three originals have a second location for at least one role. Repeating those checks from the second locations gave 19 successful checks in total. The [receipts](../../experiments/results/g26-07-serial-restore/restore.tsv) retain the original timing labels. Three controls stopped for a missing file and four supplied the wrong content. None passed.

| Serial evidence | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Original inputs checked | 9 | 7 | 16 |
| Checks including second locations | 10 | 9 | 19 |
| Selected sets available after every single omission | 1 | 0 | 1 |
| Some checked answer available after every single omission | 1 | 2 | 3 |

The [40 locations](../../experiments/results/g26-04-serial-bytes/bytes.tsv) hold 34 distinct objects. Of those, 28 have only one holder in either collection. The 13 inputs, eight models and seven certificates occupy 46,293,596 decoded bytes. The two external proofs each have two holders. Both associated certificates have only one. Losing that file prevents replay of the selected sets even if both proofs survive. The only selected set with a second holder for every role is the SAT case `4779d39ea2f2b052`. This check counts distinct deposit files in the archive. It cannot establish physical independence of storage.

Every one of the 16 historical component sums is at most ten CPU seconds. Fourteen selected calls match the receipt directly. For 02582 and 02830 the checked bytes match across two runs. All 16 lack a recorded worker exit. The replays add no timing measurements. The overall archive still contains 312 checked originals (169 SAT, 143 UNSAT), of which 215 (123 SAT, 92 UNSAT) have a qualifying historical call. The other 97 lack such a match. Separately, 22 X251 inputs (8 SAT, 14 UNSAT) still lack checked answers.

## Disposition by submission

| Reviewed commit | Finding |
|---|---|
| [G26-01](2026-12-26-G26-01-strict-check.md) · `0b4768f4e` | Accept. Strict validation rejects all 20 malformed companion copies, including eight accepted by F25-08. The unchanged copy passes. |
| [G26-02](2026-12-26-G26-02-replay-links.md) · `c99107bfb` | Accept the 212 links and their counts. Correct nested count types and error handling before recommending the validator for copies. |
| [G26-03](2026-12-26-G26-03-serial-spof.md) · `844e6b9cc` | Accept. Eight files are critical to 15 originals across 19 pairs. The larger collection changes one pair for 02807. Its input still has only one holder. |
| [G26-04](2026-12-26-G26-04-serial-bytes.md) · `b2996fb68` | Accept the inventory. The three alternate certificate paths for 02582 are inside one file. |
| [G26-05](2026-12-26-G26-05-alternate-timings.md) · `e200b046e` | Accept within the eight logs. None of the five alternative witness digests appears among the 252 matched positions or as a 16-hex prefix anywhere in those logs. The 30 unmatched positions cannot exclude a witness they did not identify. |
| [G26-06](2026-12-26-G26-06-mixed-cases.md) · `2bdf25848` | Accept. Only 02582 and `random3__200_12` have both a recovered omission and an unrecovered one in the compact table. |
| [G26-07](2026-12-26-G26-07-serial-restore.md) · `8a2e668c4` | Accept all 19 restores and seven negative controls. |
| [G26-08](2026-12-26-G26-08-verify.md) · `2180f1269` | The default command passes on the tracked checkout. Correct the option handling before recommending it for user-supplied copies. |

## A successful command can check the wrong file

In the [reader controls](../../experiments/results/cnf-opus-dec26-early-review/controls.json), a copy with one receipt changed to `rejected` failed with `--receipts DIR`. With `--receipts=DIR` or the misspelled `--receipt DIR`, the command printed `OK` for the default records. With two flags it silently used the first directory. A missing argument raised an exception. Use the documented space-separated form once and check the directory printed in the output.

Four more copies passed even though a nested count of one was replaced by `true` or `1.0` in either `results` or `verifiers`. A changed integer was rejected. List-valued IDs and verifier names caused exceptions during the recount. These issues concern how the reader handles supplied copies. The submitted files themselves matched all prior records. We preserved both original implementations and assigned corrections in [todo.md](../../todo.md).

## Reproduce the review

Use a tracked checkout with history and Python assertions enabled. The check below reads the submitted records and writes the comparison outputs to a temporary directory.

```sh
set -e
d=experiments/results/cnf-opus-dec26-early-review
out=$(mktemp -d)
python3 -B -m experiments.claude_g26_08_verify
for name in audit controls; do
  python3 -B "$d/$name.py" > "$out/$name.json"
  cmp "$out/$name.json" "$d/$name.json"
done
```

[Audit totals and file digests](../../experiments/results/cnf-opus-dec26-early-review/audit.json) · [Reader control script](../../experiments/results/cnf-opus-dec26-early-review/controls.py)
