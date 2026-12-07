# F14: coverage of the selector routes on reductions of random 3-SAT

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F9.

* **Base revision:** `d458ecec`.
* **Command (137 CPU s):** `python3 -m experiments.claude_f14_coverage_decay`.
* **Code:** [`experiments/claude_f14_coverage_decay.py`](../../experiments/claude_f14_coverage_decay.py).
* **Output:** [`experiments/results/claude-f14-coverage-decay/run.jsonl`](../../experiments/results/claude-f14-coverage-decay/run.jsonl).

## Setup

* **Inputs.** Random 3-SAT at ratio 4.26 with clauses on distinct variables,
  for n = 10, 20, 30, 40, with 20 seeds each.
* **Reduction.** Each formula goes through F9's reduction: variable groups
  and clause groups, with tables spanning two groups.
* **Builder bug found and fixed.**
  * `claude_c1_direct_lift.two_bit_source` starts port selectors at variable
    100, so groups ≥ 50 collide with selectors. The first run caught this,
    because the reduced verdict differed from φ at n = 10.
  * F14 uses a collision-free builder. F9 was unaffected, since it has at
    most 6 groups (12 bit variables).
  * Every C1/C3/R6/F3 panel in this project uses at most 3 groups, so
    **none** of the earlier results are affected.
* **Check.** Every reduced source agrees with Z3 on φ.

## Results

Entries are decided inputs over inputs of that verdict.

| n | SAT inputs | C3 | R6 | F3 exact | **F3 SAT-only heuristic** | UNSAT inputs | any route |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 15 | 0 | 0 | 0 | **7** | 5 | 0 |
| 20 | 10 | 0 | 0 | 0 | **5** | 10 | 0 |
| 30 | 16 | 0 | 0 | 0 | **3** | 4 | 0 |
| 40 | 11 | 0 | 0 | 0 | **2** | 9 | 0 |

There were 0 wrong answers, and every SAT answer is a model checked on all
source clauses.

* **The prediction holds, and more strongly than stated.** UNSAT coverage is
  already zero at n = 10. On threshold instances the forced-literal fixpoint
  never fires: every clause group is mixed and no literal is forced, so the
  exact arm declines everything. C3 and R6 decline as well, on complementary
  and mixed sides.
* **The SAT heuristic decays with n,** from 47% to 18% of SAT inputs. Its
  greedy bit decisions run into dead ends more often as the instances grow.
* **Consistent with F9's hardness.** The polynomial routes cover F3's
  two-group census almost completely: 2,822 of 2,823 inputs with the
  heuristic. On genuine reductions of hard 3-SAT they cover essentially
  nothing. The census's two-group, three-table instances were easy
  instances of a hard class.
