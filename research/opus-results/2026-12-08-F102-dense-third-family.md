# F102: a denser third family

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F101.

* **Base revision:** `8b885827`.
* **Replay command (~20 min):** `python3 -m experiments.claude_f102_dense_third_family`
* **Code:** [`experiments/claude_f102_dense_third_family.py`](../../experiments/claude_f102_dense_third_family.py).
* **Output:** [`run.json`](../../experiments/results/claude-f102-dense-third-family/run.json).

## Setup

* **Groups:** F101's (a k = 2 coupled group 0, mixed one- and two-edge
  groups with r in {4, 5}).
* **Cross tables:** **all four ends** (a0, a1, N, P), **2g to 3g tables**,
  two- or three-group.
* **Sample:** 40 inputs per g in {6, 8}, seed 20261223.
* **Route:** F93's frozen route (assembled kernels, cap 1,024 after
  reduction, 10 s). `trial()` checks every verdict.

## Results (0 wrong)

| g | SAT decided | UNSAT decided | UNSAT CPU (max) | budget stops |
|---|---:|---:|---:|---:|
| 6 | **25 / 25** (max 1.59 s) | **15 / 15** | 3.35 s | 0 |
| 8 | **25 / 25** (max 2.32 s) | **11 / 15** | **8.46 s** | 4 (over cap after reduction) |

* **The denser tables raise the UNSAT share to 30 / 80**, against 6 / 80 in
  F101.
* **Pruning applies to all 30 UNSAT inputs.** No group collapses entirely,
  but class representatives reduce the 4-cover groups.
* **At g = 8:**
  * The slowest decided input builds 936 kernels in 8.46 s, a margin of
    only 1.5 s. The next slowest is 528 kernels in 5.42 s.
  * f3d_g8_7, 13, 23 and 25 keep more than 1,024 covers after reduction,
    so the split declines and the router stops on the budget.

## Reading

* **The third family behaves like family 2.** SAT is easy. UNSAT is
  decided wherever pruning and class collapse bring the split under the
  cap, and the cost then grows with the surviving cover count, at about
  9 ms per kernel here.
* **The 8.46 s case shows the limit of the current per-kernel cost.**
  F97/F98's deduplicated normalization (about 2 ms per kernel less) should
  bring it to about 6.5 s. F98 measures that end to end.
* **The 4 over-cap inputs** are the same kind of case as F96's family-2 g = 8
  pair. They need either a larger cap with a matching per-kernel speedup,
  or a further reduction of the covers.
