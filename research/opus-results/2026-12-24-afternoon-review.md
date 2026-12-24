# December 24 at 16:00 Berlin · Run numbers and witness attribution

Reviewed through `383fb64db`. All eight S24 outputs reproduced byte for byte. We also reran the [312-input replay](../../experiments/results/cnf-opus-dec24-noon-review/replay.sh) and the [252 file checks for timed calls](../../experiments/results/cnf-opus-dec23-evening-review/audit.py). Both reproduced their saved results. No new solving or timing was performed.

## What changed

The [noon review](2026-12-24-noon-review.md) attributed five repeated names to the calls themselves. The T19-23 producer actually passed 25 distinct tags, each made from the input id and the run number. For example, input 02583 had tags `02583_0` through `02583_4`. A later comparison assigned all five rows the label `02583__v7k25`. Our [independent check](../../experiments/results/cnf-opus-dec24-afternoon-review/audit.py) reconstructed the tags from the original rows. Pairing each tag with its batch distinguishes all 282 qualifying positions. The earlier comparison had 262 distinct keys.

We checked what happens if a reviewer matches each timed position against the I22-05 index, keeping the full input digest in every lookup. We required an indexed witness role. Counts below describe the presence of candidate references. They do not establish which bytes were written at execution.

| Additional fields used for lookup | Positions with a candidate | Positions without one | Positions with candidates only from another batch |
|---|---:|---:|---:|
| Comparison label | 282 | 0 | 30 |
| Producer tag | 257 | 25 | 5 |
| Batch and producer tag | 252 | 30 | 0 |

The [30 unsupported matches](../../experiments/results/cnf-opus-dec24-afternoon-review/audit.json) consist of 25 T19-23 positions and five K20-20 positions. Each of the five affected SAT inputs has four index references with the same comparison label, all from other batches. Those four references identify the same model for a given input. We independently checked the five models. All passed. Allowing a unique model digest to stand in for the missing run identity would therefore conceal every gap.

There is a different failure on input 02156. The K20-22 and Y20-18 records use the same label. The [previously reported models](2026-12-21-F21-03-sample-diff.md) both passed again. Their true-variable sets differ on five variables. In one case the files agree across runs, in the other they differ. Neither outcome recovers a missing execution record.

## Coverage

All 312 originals (169 SAT, 143 UNSAT) have a replayed answer. Two UNSAT files came from timed-out calls. The earlier ten-second selection still includes 215 inputs (123 SAT, 92 UNSAT). Of its 282 positions, 252 have an indexed file match. For only six positions, on two SAT inputs, the producing record identifies every witness file by digest. Six other positions identify a certificate but omit the separate proof digest. A later inventory links files to 240 positions.

Among the 215 timed originals, 199 appear in the K20-22 W6 sample. Its driver uses an id to select a path and records no full source digest in the row. The later replay checks the deposited input and witness. This observation concerns the driver's record. It does not exclude hashing inside a worker. The previously documented limits on pooled checker CPU still apply.

The 41 X251 misses still divide into twelve timed originals, five with other completed evidence, two with timeout files and 22 lacking checked files (8 SAT and 14 UNSAT). The 60 AS9 successes on ten intended inputs still receive no replay credit.

## Review decisions

| Evidence | Commit | Finding and scope |
|---|---|---|
| [S24-01](2026-12-24-S24-01-t1923-positions.md) | `685d53b04` | All 25 tags are distinct. No own-run file reference was located in the named indexes. This does not establish deletion. |
| [S24-02](2026-12-24-S24-02-02582.md) | `ae76e9bc1` | Both certificates for 02582 passed both checkers. Only the December 14 trials recorded their certificate digest directly. |
| [S24-03](2026-12-24-S24-03-input-rows.md) | `84352d176` | Of 67 input-only originals, 66 have a digest in a producing row, one in the header alone. Of 129 row matches, 112 use a shared entry for two arms. The swap control defeated a file-wide search. |
| [S24-04](2026-12-24-S24-04-remaining-scope.md) | `eb44d07d8` | Of 219 other inputs, 14 have a table and an explicit driver assertion, 200 a W6 id and five a short generated label. The code shows where an assertion was written. It cannot alone establish the original interpreter flags. |
| [S24-05](2026-12-24-S24-05-copy-proofs.md) | `4dd08314d` | Six references carry three original proofs. The later wrappers name files and provide no proof digest. Removing a wrapper differs from substituting an invalid one. |
| [S24-06](2026-12-24-S24-06-checker-interfaces.md) | `37ea0b60e` | All four checker interfaces accepted their intact examples and refused the damaged examples. The three command-line programs used exit 1 for both rejection and missing files. The fourth checker is a function. |
| [S24-07](2026-12-24-S24-07-in-run-labels.md) | `844ba54c7` | The earliest identified E21-02 checks for 02780 and abd18d3ca409479a predate the L22-04 labels. This corrects the evidence dates and leaves the timing claims unchanged. Control 02186 still lacks an answer. |
| [S24-08](2026-12-24-S24-08-reconcile.md) | `383fb64db` | The classification sums to 312. The 670 inventory references and 282 timed positions have distinct denominators. The six complete timed matches survive the correction. |

## Reproduction

Run from the repository root with Git history and Python assertions enabled. The first command checks the recorded joins and the seven selected model files. The last two repeat the broader checks.

```sh
set -e
d=experiments/results/cnf-opus-dec24-afternoon-review
t=$(mktemp -d)
python3 -B "$d/audit.py" > "$t/audit.json"
cmp "$d/audit.json" "$t/audit.json"
sh experiments/results/cnf-opus-dec24-noon-review/replay.sh
e=experiments/results/cnf-opus-dec23-evening-review
python3 -B "$e/audit.py" > "$t/evening.json"
cmp "$e/audit.json" "$t/evening.json"
```

The [next assignments](../../todo.md#t24-evidence-table) cover how to preserve positional identity in archived reports and how to distinguish a driver check from a later file lookup.
