# AJ11: AG1's hard remainder at a quieter load

Written by Opus (Claude Opus 5.5) for todo.md task AJ11. Module `experiments/claude_aj11_quiet_remainder.py`, frozen at `70fd2e6ce` before the run; results in `experiments/results/aj11-quiet-remainder/run.json`.

## Protocol

- **Sources:** AG1's 15-source hard remainder, i.e. ledger rows with role `complement` that no offline, isolated or portfolio column decided. The W6 bytes were checked against the ledger SHA-256.
- **Arms:** AG1's three one-clock portfolio arms (v7k23, v7k23t, v7k25), one `AE6.call` each with a 10 s clock. Arms were rotated per source and all 45 calls ran strictly one at a time.
- **Load gate:** before each call the run waited for a 1-minute load below 4, for at most 300 s.
- **Load achieved:** **40 of 45** calls started below 4 (3.82–3.99). The other 5 started at 4.00–4.49 after the wait expired, and are flagged in `run.json`. AG1 ran at load 5–7.
- **Checking:** certified results were re-checked by v11 with D21-03's per-child timer.

## Result

| Source | Truth | AG1 (load 5–7) | v7k23 | v7k23t | v7k25 |
|---|---|---|---|---|---|
| 02498 wphp_3_8 | UNSAT | all timeout | timeout | timeout | timeout |
| 02502 wphp_4_5 | UNSAT | all timeout | timeout | timeout | timeout |
| 02524 sched_4_200 | UNSAT | all timeout | timeout | timeout | timeout |
| 02526 sched_4_400 | UNSAT | all timeout | timeout | timeout | timeout |
| 02532 wphp_subset_4_4 | UNSAT | all timeout | timeout | timeout | timeout |
| 02534 wphp_subset_5_4 | UNSAT | all timeout | timeout | timeout | timeout |
| 02542 sched_subset_4_400 | UNSAT | all timeout | timeout | timeout | timeout |
| 02806 wphp_bubble_4_64 | UNSAT | all timeout | timeout | timeout | timeout |
| 02838 wphp_commander_4_64 | UNSAT | all timeout | timeout | timeout | timeout |
| **02894 wphp_adder_3_64** | UNSAT | all timeout | **certified, tree_binary, 9.771 s, cert:ok** (checker 3.82 s) | timeout | timeout |
| 02902 wphp_adder_4_64 | UNSAT | all timeout | timeout | timeout | timeout |
| 03080 exact4_sat_164 | SAT | all timeout | timeout | timeout | timeout |
| 03118 exact4_sat_renamed_164 | SAT | all timeout | timeout | timeout | timeout |
| 03172 random_sat_198 | SAT | all timeout | timeout | timeout | timeout |
| 03190 random_sat_renamed_198 | SAT | all timeout | timeout | timeout | timeout |

| | Count |
|---|---:|
| Sources decided by some arm | **1 / 15** (02894, v7k23) |
| Wrong | 0 |

## Answer

The claim is **refuted narrowly**. At load below 4 the portfolio decides one remainder source that it did not decide at load 5–7: 02894 (wphp_adder_3_64), by v7k23's tree_binary route. That one is at the margin, though:

- the worker took **9.771 s** of the 10 s clock;
- its independent v11 check needs another 3.82 s (per-child CPU, same trial), so worker plus checker is 13.6 s, outside a combined 10 s budget.

The other 14 time out in every arm and are load-independent at this resolution. The remainder is therefore load-independent except for one clock-margin UNSAT member. A single call per arm does not show whether 02894 is decided stably.

## Reproduce

```sh
python3 -m experiments.claude_aj11_quiet_remainder SCRATCH WORK   # scratchpad venv2's Python; needs load < 4
```
