# December 18 review of the two frozen portfolio comparisons

On resuming the interrupted review, the clean shared checkout and the freshly fetched `origin/main` both pointed to `e61b0e7c1`. No December 18 Opus results had reached this repository. We reviewed the earlier AR6 and AS10 submissions and replayed the December 17 archive as a control. The new review covers nine distinct original inputs and 26 timed worker calls. [Full receipts and original bytes](../../experiments/results/cnf-opus-dec18-review/)

## One of five candidate-only decisions repeated

The original AR6 comparison of v7k23 with v7k24 had 100 successes in common, five candidate-only successes and 29 shared timeouts across 134 inputs. The union contained 57 SAT and 48 UNSAT decisions. The remainder contained 11 SAT and 18 UNSAT inputs. Only the five disagreements had follow-up trials. In four, the candidate succeeded alone in all three archived pairs. In the fifth, the baseline succeeded in one of the follow-up trials. All five are satisfiable. [Matched run history and source counts](../../experiments/results/cnf-opus-dec18-review/inventory.json)

We regenerated those five inputs from the published generators and matched their full hashes. Each policy received the same bytes and a ten-second worker CPU limit set before launching the interpreter. Every model was checked against the original CNF in a second process. The table gives worker plus checker CPU seconds for the first review pair on each source.

| Original source | Baseline v7k23 | Candidate v7k24 |
|---|---:|---:|
| Nonogram `00ee162b` | 6.95 | 2.75 |
| Graceful cycle `249f8ce6` | 0.57 | 0.57 |
| Graceful cycle `51d837a0` | 3.59 | 2.82 |
| Order-four magic square `d304bd01` | timeout | 8.03 |
| Nonogram `de45a0cc` | 6.73 | 2.58 |

The magic square was the one candidate-only decision on this host. We repeated it twice, alternating arm order. All three candidate models passed in 8.03–8.05 CPU seconds including checking. The baseline timed out three times. The other 129 panel inputs retain their original timings. This replay supplies no revised whole-panel total. [All review pairs](../../experiments/results/cnf-opus-dec18-review/runs.jsonl)

## Two refutations repeated with a smaller time cost

The manifest audit found five AR6 inputs exceeding 100,000 clauses. AS10 also included the separately generated AQ8 order-six magic square, which has 263,132 clauses. We reconciled all six recorded source labels to bytes, including the alias `magic6`. The archived three paired trials per source produced two candidate-only UNSAT decisions in each trial and four shared timeouts. [Selection and hashes](../../experiments/results/cnf-opus-dec18-review/inventory.json)

On this host both arms decided the same four inputs under the matched budget. They supplied models for the two satisfiable Nonograms and refutations for the two inconsistent Nonograms. Both timed out on the knight's tour and the order-six magic square. The two refutations still cost substantially less with the candidate. Including independent checking, v7k25g used 1.98 and 1.93 CPU seconds on `b742c872` and `c1396024`, compared with 8.95 and 8.87 for v7k23. Two satisfiable Nonogram inputs occur in both review panels. [Source-bound evidence](../../experiments/results/cnf-opus-dec18-review/evidence/)

## What was checked

The 19 successful worker calls produced 15 models and four RUP refutations. Seven worker calls timed out. The replay verified every successful artifact, then rejected 15 all-false replacement models and all four refutations rebound to a known satisfiable sibling. The invalid proofs carried the matching sibling hash, so rejection exercised the proof check. Each source and returned witness is archived. The additional validation time used to build the review archive is outside the budget. The recorded combined CPU time includes the successful worker and one independent verifier process, including their interpreter startup and exit. It excludes orchestration and benchmark generation. Absolute timings are host-specific. [Verification receipts](../../experiments/results/cnf-opus-dec18-review/checks.json)

From the repository root, run the following with assertions enabled. The first two commands need only the committed files. The final two repeat the worker calls, whose timings can vary.

```sh
python3 experiments/results/cnf-opus-dec18-review/inventory.py
python3 experiments/results/cnf-opus-dec18-review/verify.py
python3 experiments/results/cnf-opus-dec18-review/replay.py /tmp/oracle-dec18
python3 experiments/results/cnf-opus-dec18-review/replay.py /tmp/oracle-dec18 --repeat-magic
```
