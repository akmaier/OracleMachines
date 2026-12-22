# December 22, 2026 · 08:00 Berlin review

Reviewed the 18 incoming commits from `b1f163b9e` through `42b53004d`. The [H22 index](../../experiments/results/h22-12-index/index.json) identifies the producer revisions and commands. The [recount](../../experiments/results/cnf-opus-dec22-morning-review/audit.json) separates recorded decisions, earlier evidence on identical input bytes and timing.

## Every previously unlabelled X253 input now has an answer we can check

The prior review verified four G22-11 bundles. Its count of one corroborated AJ5 answer applied to that deposit. H22-04 found earlier compressed files. We independently read all three named archives, verified the original CNF hash for each member, checked all models against the clauses and replayed the certificates with the existing v11 checker. All 92 candidates passed. They contain 53 distinct main witness files and cover 46 original inputs.

| Deposition | Candidate records | Original inputs | Overlap with earlier rows |
|---|---:|---:|---:|
| December 16 paired evidence | 80 | 39 | 0 |
| December 16 ripple replays | 8 | 4 | 0 |
| G22-11 | 4 | 4 | 1 |

The shared input is `random3__200_0`. We corrected the earlier note, which named `random3__164_15`. All 92 candidate format fields are null in the H22-04 JSON. The files themselves contain 81 model records, nine version 1 certificates and two version 11 certificates. The [review ledger](../../experiments/results/cnf-opus-dec22-morning-review/checked.json) preserves each format, archive location and digest. Of the 162 inputs without a complete bundle in this scan, eight have a raw proof, two more have input bytes and 152 have only digest references.

We separately replayed twelve saved reverse unit propagation (RUP) proofs using the repository’s `check_saved.py`. Each proof passed on the exact original bytes. All twelve failed on satisfiable subsets, and a bare empty clause failed on every original. Four sources overlap the bundles. Three have identical proof bytes, while `random3__200_12` has a different proof of the same verdict. Eight inputs gain evidence through raw proofs alone. We count those separately because they have no certificate wrapper in the scan.

| Evidence for the 208 X253 inputs | Complete bundles | Including raw checks |
|---|---:|---:|
| AJ5 answer independently corroborated | 43 (40 SAT, 3 UNSAT) | 44 (40 SAT, 4 UNSAT) |
| Witness on an AJ5 miss | 3 UNSAT | 10 UNSAT |
| AJ5 answer without a corresponding witness here | 141 | 140 |
| Neither | 21 | 14 |

All 50 inputs without prior labels now have checks, 38 SAT and 12 UNSAT. The 14 inputs with neither an AJ5 answer nor a witness here have two prior SAT and twelve prior UNSAT labels. A prior label alone earns no replay credit. AJ5 recorded no checker CPU and retained no witnesses in its inventory. The older evidence supplies no AJ5 timing.

## Count distinct inputs across deposits

| Cumulative scope | SAT | UNSAT | Total |
|---|---:|---:|---:|
| Earlier H22-02 selection | 125 | 130 | 255 |
| Include the two December 16 compressed archives | 164 | 133 | 297 |
| Include raw RUP checks | 164 | 141 | 305 |

We matched full input hashes. Four X253 originals were already in the 255. No X253 input is in W6, which still contributes 216. The two W6 files seen only after timeouts in this selection remain separate. The 557 historical records in H22-02 contain 288 distinct sets of roles and digests, including one source-only set. Of these, 287 include a witness and 285 occur on a completed record.

The 41 earlier X251 misses still split into 12 with a recorded serial fit (7 SAT, 5 UNSAT), four with completed evidence outside the fit group, two with timeout files alone and 23 with no witness in these deposits (9 prior SAT, 14 prior UNSAT). We recomputed the worker plus checker total from the same call. The best available totals for `02298`, `02798`, `02870` and `02894` are 11.148, 10.158, 10.847 and 13.586 CPU seconds. Across 53 fitting calls in the original four deposits, only two control inputs bind every witness digest at execution. The 12 W6 inputs have later digests only.

## X260 decision

We retain X260 as a receipt comparison. The first 3,500 W6 records include 3,473 joint answers (1,938 SAT and 1,535 UNSAT), one reference-only SAT answer and 26 joint misses (10 SAT and 16 UNSAT). Both repetitions of `02403` succeeded in both arms. The other 3,499 cases have no paired repetitions here. The W6 receipts lack individual checker times and witness digests. The single difference does not establish a reproducible loss or explain its cause.

On the 270 panel records, 174 were common and 93 had neither answer. Three candidate-only records stayed discordant on both repeats. Only the initial discordances received repeats. Input hashes are absent in the panel rows, so three record keys cannot establish three distinct new original files. No baseline change or gain in verified timed coverage follows. X259’s stopped W6 run remains unverified.

## Reproduction and limits

Run from the repository root with assertions enabled. Replay uses existing evidence only. The commands below leave producer outputs intact.

```sh
r=experiments/results/cnf-opus-dec22-morning-review
d=experiments/results/cnf-opus-dec16-noon
tmp=$(mktemp -d)
python3 "$r/verify_archives.py" > "$tmp/checked.json" && cmp "$tmp/checked.json" "$r/checked.json"
PYTHONPATH=. python3 "$d/check_saved.py" > "$tmp/proofs.json" && cmp "$tmp/proofs.json" "$d/proof-checks.json"
python3 "$r/audit.py" > "$tmp/audit.json" && cmp "$tmp/audit.json" "$r/audit.json"
```

- In isolated output directories H22-01, 02, 03, 05, 06, 08, 09 and 10 regenerated identical JSON. H22-07 matched the 20 fixture classifications and three real controls. Interpreter paths, temporary paths and CPU readings vary. Missing inputs triggered a process failure. A summary alone cannot explain a failed check.
- H22-04’s duplicate, omission and raw-proof addendum checks reproduced. We checked the positive archives and the 101,021 tracked paths at `cd290a1fb`. We did not independently repeat the whole scan for absences. Its boundaries include filename filters, a 64 MiB JSON limit and exclusions for nested archives, scratch and Git history. All absence statements refer to this reviewed selection.
- H22-11 agreed in a disposable clone and a 15-file copy. Twelve source swaps failed their hash checks. Three missing proof files caused process failures. Omitting v8 disabled all three certificate replays. The 15 files suffice for this check. Minimality remains untested.
- H22-12 found all 36 paths in a fresh clone and rebuilt the same index as the checkout. With the original output path the saved index differs only in its own result commits. H22-10 confirms all 41 K20-13 records lack checker CPU. The 12 K20-14 SAT receipts still lack archived witnesses.

The [next assignments](../../todo.md#i22-evidence-table) prioritize preserving per-source evidence and exposing coverage boundaries.
