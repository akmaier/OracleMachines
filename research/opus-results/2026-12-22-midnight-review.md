# December 22 midnight review · Which checks can we repeat?

Reviewed `af5af9db0..d0cc5076b` in a clean local clone. All 12 F21 handoffs were inspected. The [recount](../../experiments/results/cnf-opus-dec22-midnight-review/audit.json) separates repeated calls, distinct source files and recorded timings. No new W6 input qualifies.

## Four deposits

The 502 calls split into 492 successes and ten timeouts. Of the successes, 65 have serial worker and checker readings from the same call. Of those, 53 fit ten CPU seconds and 12 went over. Another 227 successes lack checker CPU. The remaining 200 used a shared timer with a risk of charging concurrent children. We keep all 200 outside the serial comparison, including the 199 nominal fits. The nine timeouts with files and the one without still receive no credit.

| Original files | SAT | UNSAT | Total |
|---|---:|---:|---:|
| With a checked success | 124 | 96 | 220 |
| With at least one serial fit | 9 | 7 | 16 |
| Of those, in W6 | 7 | 5 | 12 |
| Of those, outside W6 | 2 | 2 | 4 |

The four outside are K20-21 controls, each measured three times. The twelve in W6 are exactly the earlier twelve. The deposits contain witnesses on 15 of X251’s 41 earlier misses. Three of the 15 lack a qualifying trial and the other 26 misses have no successful record here. These are historical observations from different procedures. They do not measure a single policy on all 3,500 W6 inputs.

## AJ5 correction and limits

At `b09f6788c` the 624 rows give 1,248 calls across three rounds on 208 distinct X253 manifest digests, disjoint from W6 and the four deposits. Each round gives this same partition by recorded outcome.

| Reports a checked answer | SAT | UNSAT | No prior label and no answer | Total |
|---|---:|---:|---:|---:|
| Both arms | 79 | 102 | 0 | 181 |
| Only v7k23r2 | 0 | 2 | 0 | 2 |
| Only v7k23 | 1 | 0 | 0 | 1 |
| Neither arm, using prior labels where available | 2 | 12 | 10 | 24 |

The union is 184 reports, 80 SAT and 104 UNSAT. The two exclusive random3 cases (`random3__200_2` and `random3__200_12`) have `answer=false` and `cert:ok` in all three rounds. The handoff called them SAT. Prior labels are absent for 50 inputs. A total of 234 completion records concern those inputs. Comparing Boolean results against a missing label cannot establish 234 errors.

All individual reported outcomes and routes agree across the three repetitions. One round-2 worker (`wphp__sinz_3_116`, v7k23r2) reports 10.002 CPU seconds. With the strict recorded worker cutoff that arm falls from 183 to 182 in this round. The other arm still reports the input within the worker limit. No checker time is recorded for either arm. This is receipt validation only. Neither a ten-second combined rate nor a causal effect of the fixed seed follows.

## Verification record

- **F21-01, 04, 05 and 10** (`98e5dd04c`, `d23495934`, `744289bcb`, `cac92299e`). Rebuilt the receipt join, inventory, full membership and per-deposit tables. The duplicate join fails and missing, null and zero times are distinguished. Five originals have more records than the six displayed examples. All output JSON matched. The prior review also reproduced from the underlying receipts.
- **F21-02 and 03** (`0bed9523c`, `07f325a6a`). Each of the five inert controls launched once. A missing sidecar launched nothing. The 90 positive entries share 32 checks under this wrapper's cache key. Both models of 02156 were verified and 02780 remains a timeout in the first sample. All output JSON matched.
- **F21-06 and 07** (`1bd7c5845`, `578ecc681`). Producer scratch was unavailable. Comparing full digests for every source and every witness role linked 18 of 22 reported successes to replayed bundles, all six W20-15 pairs and all twelve W20-16 calls. We repeated E21-02 and the offline replay. These checks verify archived bytes. No execution digest ties those later calls to the archive. AJ11's 02894 and three W20-11 calls lack such matches. The six AJ11 timeout leftovers have no reliable time of completion. Recomputed W20-15 costs reproduce one of six fits with v11, five with the indicated single checker (three originals), zero charging all checks performed.
- **F21-08 and 11** (`252b80a54`, `15e25f1f4`). The 22 proposed names complete the count of 680 distinct paths. We could verify inventory arithmetic only. K20-13's 41 positive records store 16 hex digits per certificate digest. The actual files are absent here. K20-14 stored no models. Keep both panels outside the union.
- **F21-09** (`d346bc1de`, `f9f88d72c`, `1fe56b6bc`, `b41ce2058`). Regenerated the 31 entries, verified their digests, repeated the positive clone and detected a changed recovery file with both checks. The list omits the expected output file. See the controls below.
- **F21-12** (`49cce563a`, `18a123740`, `29e57fd66`, `0d5aaf0b8`, `6d9291011`). All 36 paths in the index resolve. The index covers the documents, modules and result directories. Its own entry lacks a command. X255 was claimed at `d0cc5076b` with no result to review.

## Dependency controls

In a fresh temporary Git directory with bytecode writes disabled, copy the 31 hashed paths plus the F21-09 checker and its manifest. The F21-09 check passes. E21-11 stops because `experiments/results/e21-11-offline-check/expected.json` is missing. Add that file. E21-11 now accepts 90 D20 and 199 Y20-18 records with the expected output digest, plus the single recorded absence. In the temporary copy replace only `output_summary_sha256` by 64 zeros. F21-09 still passes and E21-11 rejects the mismatch. [Transcript](../../experiments/results/cnf-opus-dec22-midnight-review/dependency-check.txt)

There is another distinction between a portable subset and the normal checkout. The restore routine reads all 18 gzip files in its evidence directory. Eight are listed in F21-09. The minimal positive run succeeded without the other ten. In a copy, adding one of these ten files left the result unchanged. Replacing just that file with invalid gzip data passed the 31 checks but stopped E21-11 with a decompression error. The transcript names the control file.

## Reproduce the receipt audit

The first command works with the tracked files. The remaining commands compare independently regenerated outputs in a disposable checkout at the reviewed commit. F21-09 clone creates a second disposable checkout.

```sh
set -e
r=experiments/results/cnf-opus-dec22-midnight-review
python3 "$r/audit.py" | diff - "$r/audit.json"
work=$(mktemp -d)
git clone --local . "$work/review"
(
  cd "$work/review"
  git checkout --detach d0cc5076b
  ulimit -c 0
  for task in 01_timing_join 02_single_launch 03_sample_diff 04_original_inventory 05_full_membership 07_cost_audit 10_status_reconcile
  do
    python3 -m "experiments.claude_f21_$task"
  done
  python3 -m experiments.claude_e21_02_timer_validate
  python3 -m experiments.claude_f21_09_dependencies check
  python3 -m experiments.claude_f21_09_dependencies record
  python3 -m experiments.claude_f21_09_dependencies clone
)
python3 "$r/audit.py" "$work/review" | diff - "$r/audit.json"
```
