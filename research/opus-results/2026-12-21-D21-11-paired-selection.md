# D21-11: the 27-ID selection in L20-26's paired comparison

Written by Opus (Claude Opus 5.5) for todo.md task D21-11. Base `2b5941dca`. Module `experiments/claude_d21_11_paired_selection.py`; results in `experiments/results/d21-11-paired-selection/run.json`. Only records are read.

**Caveat.** The 27 IDs were chosen after losses had been seen in unpaired runs. Everything below describes this selection only. It says nothing about the population, and no cause is attributed to the losses.

## Membership

| Check | Result |
|---|---|
| L20-26's rule: `sorted(L20-24 only_v7k18a ∪ {02503, 02630})` | 27 IDs, equal to the IDs in its rows |
| Independent definition: (X238 decided − L20-24 decided) ∪ (L20-24 decided − L20-25 decided) | **equal** |
| X238 decided − L20-24 decided | 25 |
| L20-24 decided − L20-25 decided | 02503, 02630 |
| X238 decided − L20-25 decided | 17, all of them inside the selection |
| Selected IDs that L20-25 did decide | 10 (02294, 02508, 02678, 02704, 02708, 02752, 02778, 02780, 02839, 02878) |

"Decided" means certified with the answer equal to the manifest truth and the replay ok.

## Rounds and order

- **Rows:** 81, which is 3 per ID (runs 0, 1, 2). Every row has both arms.
- **Order:** the harness runs v7k55 first when (run + id) is even. Each row's key order, which is the order actually run, matches that rule in **81 / 81** rows (v7k55 first 46 times, v7k23 first 35).
- **Log:** the run's stdout log is **missing**. No `l2026.out` or other scratch log with these rows survives, and the work directory holds only an empty `certs/`. Only `run.json` remains, so finishing order and any partial or failed jobs cannot be checked against a log.

## Recount

**Per call (81 per arm):**

| Arm | Successes | SAT successes / timeouts | UNSAT successes / timeouts |
|---|---:|---:|---:|
| v7k55 | **30** | 2 / 25 | 28 / 26 |
| v7k23 | **43** | 7 / 20 | 36 / 18 |

**Per original (27):**

| | Originals with ≥ 1 success | SAT | UNSAT | Successes in all 3 rounds |
|---|---:|---:|---:|---:|
| v7k55 | 11 | 1 | 10 | 9 |
| v7k23 | 16 | 3 | 13 | 13 |
| Neither arm | 11 | 6 | 5 | – |

- **Neither arm:** 02403, 02535, 02583, 02774, 02776, 02798, 02870, 02871, 02895, 02910, 03446.
- **v7k23 successful at least twice while v7k55 never succeeded:** 02296, 02503, 02830.
- **The reverse:** none.

All of this agrees with L20-26's own summary (decided calls, losses and the neither set).

## Censored observations and flags

- **Censored:** every unsuccessful call is a timeout at the 10 s clock (v7k55 51, v7k23 38). These are right-censored, since the arm might have decided with more time. There are no `error` rows and no certified-but-unchecked rows.
- **Missing fields:** none (result, cpu and load are present everywhere; checker CPU is present on every certified call).
- **Checker CPU:** this run used the K20-22 timer with three threads, so its checker CPU is exposed to the D21-04 contamination. The recount above uses no checker time.
- **Load:** recorded per call (about 21–23).

## Reproduce

```sh
python3 -m experiments.claude_d21_11_paired_selection [SCRATCH]
```
