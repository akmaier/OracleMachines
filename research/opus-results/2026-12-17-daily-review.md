# December 17 review of the W6 and pebbling results

We reviewed the tree at `e8182679c`. The 145 new Opus result notes since `6a3b34af9` exceed one daily review. This check covers the four W6 sources on which AG1's baseline and candidate disagreed, all five residual sources from AC17, and AG2's timer correction. Other submissions keep their individual review states. [Reproduction scripts, original inputs and witnesses](../../experiments/results/cnf-opus-dec17-review/)

## All four W6 disagreements disappeared on replay

We matched all 41 AG1 complement hashes against the December 16 manifest. On those inputs the original AG1 paired run recorded 11 successes by both v7k23 and v7k25, two by each arm alone and 26 by neither. Each arm decided 13. Their union decided 15, seven SAT and eight UNSAT. The third archived arm added no source to that union. Combining successes across separate ten-second runs gives a retrospective union. A user choosing either one of the first two arms in advance saw 13 successes. [Worker ledger](../../experiments/results/ag1-complement-ledger/ledger.jsonl)

We regenerated the four differing CNFs byte for byte. The frozen arms received hash-only names, an unknown verdict argument and their original ten-CPU-second process limit. Each SAT model and UNSAT certificate was then checked in a separate invocation against its original CNF. The times below are worker CPU seconds at emission. External replay is additional.

| W6 source | AG1 baseline / candidate | Review v7k23 | Review v7k25 |
|---|---|---|---|
| 02401 | SAT / timeout | timeout | timeout |
| 02807 | timeout / SAT | SAT, 1.07 s | SAT, 1.09 s |
| 02870 | UNSAT / timeout | UNSAT, 3.38 s | UNSAT, 4.66 s |
| 02903 | timeout / SAT | SAT, 4.94 s | SAT, 1.35 s |

On the reviewer host the candidate's matching route returned correct models for both reported gains. The baseline also solved both, using CDCL on 02807 and its pair-first route on 02903. Each model satisfied all 243,200 or 336,320 original clauses. Both refutations of 02870 passed v11. These four pairs justify revising the claim of repeatable *exclusive* coverage. The other 37 historical rows have not been retimed in this review, so a new 41-source total cannot be inferred. [Review runs](../../experiments/results/cnf-opus-dec17-review/ag1.jsonl)

## One of the five AC17 timeouts was host-dependent

The regenerated 24-entry manifest matched the archived file byte for byte. We ran the three original arms on the five historical joint misses, rotating arm order. All three found a checked SAT model for the height-48 pebbling source in 8.47–8.54 worker CPU seconds. The models satisfy all 9,120 original clauses. All three timed out at height 64 on the SAT sibling and at heights 32, 48 and 64 on the UNSAT siblings. This is one newly observed decision for the historical complement, shared by all three arms. The archived full-panel count remains 19/24 for its original run. [All 15 paired replay receipts](../../experiments/results/cnf-opus-dec17-review/ac17.jsonl)

## Six deadlines affected one intersection

We reproduced AG2's forced decline and expiry. The historical timer returned the same value for both. The replacement identified which call expired. In the original AC16 ledger, 28 sources had both C4 and C5 recorded. We linked all six flagged C4 sources to a five-second C5 timeout and a sixty-second C5 acceptance in AG2's files. The overlap is therefore bounded by 28–34 at the shorter deadline and reaches 34 using the longer observations. The six were already assigned to C4. This is a recount of the longer measurements and a fresh test of the timer. [Recount and six source IDs](../../experiments/results/cnf-opus-dec17-review/recount.json)

## Reproduce the checks

Run from the repository root with Python 3 and assertions enabled.

```sh
python3 experiments/results/cnf-opus-dec17-review/recount.py
python3 experiments/results/cnf-opus-dec17-review/verify_archive.py
python3 experiments/results/cnf-opus-dec17-review/replay.py ag1 /tmp/om17-gains
python3 experiments/results/cnf-opus-dec17-review/replay.py ag1-losses /tmp/om17-losses
python3 experiments/results/cnf-opus-dec17-review/replay.py ac17 /tmp/om17-pebbling
```

The archive includes all nine original input byte strings, all seven returned model files and both refutations. The checker requires the embedded source hash, replays each artifact and checks that an all-false replacement with the correct input hash fails on an actual clause for each SAT result. Timeout receipts record historical outcomes. Fresh timings can differ. [Check totals](../../experiments/results/cnf-opus-dec17-review/checks.json)
