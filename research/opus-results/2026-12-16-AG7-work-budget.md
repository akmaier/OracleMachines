# AG7: AC16's ordered partition with a deterministic work budget per membership predicate. The work unit is one executed Python line (`sys.monitoring` LINE event) and the budget is B = 300 M units, roughly the 5 s CPU cutoff on this host. Each attempt provably ends within B units, and its unit count is a function of the input bytes. On 194 sources under two load conditions (as is; six CPU burners, load to 10), the work-budget partition is identical across conditions, down to every unit count. It also matches the CPU-cutoff partition, which did not change under this load either: the same six C5 attempts stay unresolved in every run, and there are 68 checked decisions and 0 verification failures each time. An exhausted attempt costs 44–51 s of instrumented CPU against 5.0 s for a CPU cap

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG7.

## Definition and termination (`experiments/claude_ag7_work_budget.py`)

**Work unit.** One LINE event of `sys.monitoring`: one executed Python source line, in the predicate's own code and in every Python function it calls.

**Budget.** B = 300,000,000 units per predicate attempt, fixed before the panel. Calibration on AG2's development chains: C4 / C5 execute 24–78 M units per uninstrumented CPU second, so B is about AC16's 5 s cutoff. When the counter passes B, the callback switches events off and raises `Exhausted`.

**Termination (proof).**
* The predicates (C0–C6 of AC16) run Python code and C builtins on finite data: list, dict and set operations, sorting, regex on bounded bytes. Every builtin call on finite data terminates.
* A non-terminating attempt would therefore execute infinitely many Python lines. The counter passes B after finitely many, and the attempt ends.
* So every attempt ends as accept, decline, exhausted or error after at most B units.
* The predicates use no clocks and no unseeded randomness, and the line sequence depends only on the input (and the Python build). The outcome and the unit count are therefore independent of CPU speed and load. This is confirmed below: unit counts were identical in both conditions.

**Outcomes.** As in AG2's `ag2-1` ledger, with `exhausted` in place of `cap`. A source whose first non-declining test is exhausted or capped gets cell `unknown`. The assigned cell is decided by AC16.decide (10 s CPU) and checked on the source.

## Panel and conditions

**Sources (194).**
* 76 chain sources from AC16: 36 AB3 signed adders and 40 AC4 development chains.
* 68 W6 sources whose C4 or C5 test took ≥ 0.1 s in AC16.
* 50 further W6 sources (seed `ag7:w6`).

**Definitions.** `cpu`: AG2's 5 s CPU slice. `work`: budget B.

**Conditions.**

| condition | load average, start → end |
|---|---|
| as is | 5.6 → 4.4 |
| loaded (six CPU-bound burners running) | 4.4 → 10.1 |

**Second hardware.** Only one machine was available.

**Results files:** `run.jsonl` `731e9927…`, `run.json` `5ba85b5f…`.

## Result

| run | C1 | C2 | C4 | C5 | C6 | C7 | unknown | unresolved memberships | checked decisions | verification failures |
|---|---|---|---|---|---|---|---|---|---|---|
| as is / cpu | 4 | 4 | 40 | 20 | 36 | 90 | 0 | 6 | 68 | 0 |
| as is / work | 4 | 4 | 40 | 20 | 36 | 90 | 0 | 6 | 68 | 0 |
| loaded / cpu | 4 | 4 | 40 | 20 | 36 | 90 | 0 | 6 | 68 | 0 |
| loaded / work | 4 | 4 | 40 | 20 | 36 | 90 | 0 | 6 | 68 | 0 |

**Changes.**

| comparison | first-match (cell) changes | membership changes | other |
|---|---|---|---|
| work: as is vs loaded | **0** | **0** | unit counts identical on every attempt |
| cpu: as is vs loaded | 0 | 0 | — |
| cpu vs work, as is | 0 | — | — |
| cpu vs work, loaded | 0 | — | — |

**Unresolved memberships.** The same six in every run: C5 on ab3:10_64_{unsat, sat}, ab3:12_16_{unsat, sat} and ab3:12_64_{unsat, sat}. These are AG2's flagged caps. All six belong to C4 first, so no cell is `unknown`.

| run | cost of each exhausted / capped attempt |
|---|---|
| cpu | 5.00–5.01 s CPU each (cap) |
| work, as is | 300,000,001 units, 44.0–46.3 s instrumented CPU each |
| work, loaded | 300,000,001 units, 47.9–50.7 s instrumented CPU each |

The same attempts are C5 members given more work. AG2's 60 s CPU rerun accepts them, and calibration counted 578 M and 674 M units to completion on two of them.

## Reading

* **The work-unit definition removes the host from the partition.** Same cells, memberships and unit counts under both loads. It is a deterministic function of the input bytes, with a termination proof that does not depend on time.
* **Here the CPU-cutoff partition was also stable, so the panel shows no difference between the definitions.** A process-CPU cutoff is insensitive to other processes except through shared caches, and these six unknowns sit well above the cutoff (7.4–38 s). The definitions would diverge for predicates that finish near 5 s, or across hardware. Neither occurred in this panel, and a second machine was not available.
* **The price is instrumentation.** Counting costs 4–12× CPU, so an exhausted attempt costs about 45–50 s instead of 5 s. A production version would count coarser units, for example propagation probes inside C4 / C5 instead of every line. Those are equally deterministic, but each predicate's code would have to count them explicitly.
* **Unknowns are explicit in both definitions.** The six C5 attempts are `exhausted` or `cap`, never `decline`, which keeps AG2's correction.

## Files

* Code: `experiments/claude_ag7_work_budget.py`
* Results: `experiments/results/ag7-work-budget/run.jsonl` (all four passes), `run.json`
