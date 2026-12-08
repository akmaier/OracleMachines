# F101: a third multi-group family at g = 6 and 8

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F86.

* **Base revision:** `20d4d9ff`.
* **Replay command (~15 min):** `python3 -m experiments.claude_f101_third_family`
* **Code:** [`experiments/claude_f101_third_family.py`](../../experiments/claude_f101_third_family.py).
* **Output:** [`run.json`](../../experiments/results/claude-f101-third-family/run.json).

## Family 3

* **Group 0** is an R4 coupled group with k = 2 (r = 6). F18 and F80 used
  k = 1.
* **Groups 1 to g − 1** are `graph_family` parts with r drawn from {4, 5}
  and one or two edges, drawn independently per group. So one input mixes
  2-cover and 4-cover groups.
* **Cross tables:** g − 1 to 2g, two- or three-group with probability 1/2,
  using **only the N and P ends**.
* **Sample:** 40 inputs per g in {6, 8}, seed 20261222.
* **Route:** F93's frozen route (assembled kernels, cap 1,024 after
  reduction, 10 s). `trial()` checks every verdict.

## Results

| g | SAT decided | UNSAT decided | max decided CPU | covers per group seen |
|---|---:|---:|---:|---|
| 6 | **38 / 38** (joint state) | **2 / 2** (split) | 1.66 s | 2 and 4 (36 inputs), all 4 (2 inputs) |
| 8 | **36 / 36** (joint state) | **4 / 4** (split) | 2.35 s | 2 and 4 (39 inputs), all 4 (1 input) |

**80 / 80 decided, 0 wrong.**

The UNSAT inputs build 4–56 kernels each and finish in 1.20–1.84 s.
Pruning applies to 3 of the 6; class collapse reduces the rest.

## Reading

* **The route carries over to a third family without change:** mixed
  group sizes, a k = 2 coupled group, and cross tables restricted to N/P
  with three-group tables.
* **UNSAT is rare here** (6 / 80). Cross tables on the N/P ends constrain
  less than tables on all four ends. The UNSAT inputs that do occur are
  small splits after reduction.
* **Generator coverage so far:**
  * F18 / F30 (g = 2–10);
  * family 2 (F80: 4-cover groups, three-group tables);
  * family 3 (this task).

  All three are decided wherever the split's reduced cover count fits the
  cap and the budget.
