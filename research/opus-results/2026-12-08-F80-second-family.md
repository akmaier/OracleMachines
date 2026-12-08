# F80: a second multi-group generator at g = 6, 7 and 8

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F79.

* **Base revision:** `1db364dd`.
* **Replay command (~30 min):** `python3 -m experiments.claude_f80_second_family`
* **Code:** [`experiments/claude_f80_second_family.py`](../../experiments/claude_f80_second_family.py).
* **Output:** [`run.json`](../../experiments/results/claude-f80-second-family/run.json).

## Family 2

* **Group 0** is F18's R4 coupled group.
* **Groups 1 to g − 1** are `graph_family` with r = 5 and two edges, (0, 1)
  and (2, 3). F18 used r = 4 with one edge.
* **Cross tables:** g − 1 to 2g of them. Each is, with probability 1/2,
  either a two-group table [x_i, y_j, y_j] or a **three-group table**
  [x_i, y_j, z_k]; F30 used only two-group tables.
* **Sample:** 40 inputs per g, seed 20261220.
* **Route:** F75's frozen route (cap 512, 10 s). `trial()` checks every
  verdict.

## Results

| g | SAT decided | UNSAT decided | UNSAT status | covers per group | joint covers | max decided CPU |
|---|---:|---:|---|---|---:|---:|
| 6 | 33 / 33 | **0 / 7** | budget (all over cap) | 2 (group 0), 4 (others) | 2,048 | 1.50 s |
| 7 | 36 / 36 | **0 / 4** | budget (all over cap) | 2, 4 | 8,192 | 1.96 s |
| 8 | 37 / 37 | **0 / 3** | budget (all over cap) | 2, 4 | 32,768 | 2.37 s |

**0 wrong.** Every SAT input is decided by the joint state, including with
three-group tables.

## Reading

* **The capture, the joint-state search and the SAT path carry over to
  family 2 unchanged.** That includes three-group cross tables, which
  F70's search handles: each table is checked when its last group is
  assigned.
* **None of the 14 UNSAT inputs is decided.** Each two-edge group has 4
  minimal covers (2 × 2), so the split needs 2 · 4^(g−1) joint covers,
  which is over the cap of 512 already at g = 6.
  * **The cap is checked before F66's probes,** so pruning and collapse
    never run. The step declines, and the router then hits the budget.
  * On F18's family (2 covers per group) the cap first binds at g = 10
    (1,024). Here it binds at g = 6. At g = 5, 2 · 4^4 = 512 equals the cap,
    which the step still allows.
* **The cap was never the real cost limit.** The real limit is the number
  of kernels built after pruning and collapse:
  * at g = 10 on F18's family, 32–480 of 1,024 (F76);
  * whether family 2's 4-cover groups prune and collapse is unmeasured.
* **F83 is added:**
  * measure the kernels left after pruning and collapse on these 14
    inputs, uncapped;
  * test a variant that applies the cap to that reduced count instead of
    the raw joint count.
