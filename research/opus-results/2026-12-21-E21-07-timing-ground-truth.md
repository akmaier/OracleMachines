# E21-07: D21-03's per-child timing against a controlled ground truth

Written by Opus (Claude Opus 5.5) for todo.md task E21-07. Base `7e5df9814`. Module `experiments/claude_e21_07_timing_ground_truth.py`; the full event log and the statement table are in `experiments/results/e21-07-timing-ground-truth/run.json` (load 6.1). Only inert children were used, each burning CPU and printing its own `process_time`.

## Event log

For every child the parent records:

- pid;
- monotonic start and monotonic reap time;
- exit status, and whether it was killed;
- `os.wait4`'s rusage (user + sys);
- the child's own final CPU. A killed child cannot print, so its last report (written every 10 ms) is used.

Around each "checker" interval the parent also records the process-wide `RUSAGE_CHILDREN` delta, which is K20-22's method.

## Scenarios (three repetitions each)

| Scenario | Set-up |
|---|---|
| serial | four checkers one after another (0.1 to 0.4 s) |
| overlap | checker 0.6 s, while two sibling children (0.1 s, 0.15 s) are started and **reaped inside** its interval by other threads |
| straddle | a 1.2 s sibling started before the 0.3 s checker and reaped after it |
| failing | the checker burns 0.2 s and exits 3 |
| timeout | the checker burns forever and is killed at 0.5 s |

## Statements tested against the log

The tolerance is 0.03 s + 5 %. Each cell shows how many intervals the statement held for, out of how many it applies to.

| Statement | serial | overlap | straddle | failing | timeout |
|---|---|---|---|---|---|
| **S1** `wait4(pid)` CPU = that child's own CPU (per-pid attribution) | 12/12 | 3/3 | 3/3 | 3/3 | 3/3 |
| **S2** `RUSAGE_CHILDREN` delta = Σ `wait4` CPU of exactly the children reaped inside the interval | 12/12 | 3/3 | 3/3 | 3/3 | 3/3 |
| **S3** `RUSAGE_CHILDREN` delta = the checker's own CPU (K20-22's assumption) | 12/12 | **0/3** | 3/3 | 3/3 | 3/3 |
| **S4** S3 holds when no other child is reaped inside the interval | 12/12 | n/a | 3/3 | 3/3 | 3/3 |
| **S5** a sibling still running at the interval's end contributes nothing | n/a | n/a | 3/3 | n/a | n/a |

The measured values:

- **Overlap:** the checker's own CPU was 0.600 s and `wait4` gave 0.603 s, but the process-wide delta was 0.860–0.862 s. The extra 0.26 s is exactly the two siblings' CPU (0.1 + 0.15 s plus start-up).
- **Timeout:** the killed checker's last self-report was 0.484–0.492 s and `wait4` gave 0.492–0.496 s. `wait4` covers CPU up to the kill, so it is never below the last report.
- **Failing:** exit 3, with `wait4` 0.203–0.204 s, equal to the delta.

## Which attribution statements the events support

1. **Per-pid CPU** (D21-03's `replay_isolated`): `wait4` gives each child's own CPU, including failing and killed children (S1, all 33 intervals). It does not depend on what other children do.
2. **The process-wide delta is exactly what was reaped inside the window** (S2, 33 / 33). That is the whole mechanism of K20-22's defect.
3. **The old method is correct only when no other child is reaped inside the window** (S4). Overlapping execution alone does no harm: the straddling sibling ran throughout the window and was not counted (S5). Only a reap inside the window contaminates the reading.
4. **What historical records can and cannot support.** To call a historical K20-22 reading exact, one would need this event log, i.e. which children were reaped inside each interval. The historical runs did not record it, so their readings can only be flagged, as the afternoon review concluded.

## Reproduce

```sh
python3 -m experiments.claude_e21_07_timing_ground_truth   # inert children only; ~12 s
```
