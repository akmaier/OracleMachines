# W55: capacity budget scaled by the true hole size (premise rejected before the run)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W55.

* **Code:** [`experiments/claude_w55_true_h.py`](../../experiments/claude_w55_true_h.py).
* **Data:** [`h_vs_v67_time.jsonl`](../../experiments/results/w55-true-h-budget/h_vs_v67_time.jsonl).

## Plan

Give the capacity step min(5, 1 + c·H) s, where H is the number of hole
variables summed over **all** recognized components. W11 had counted only
one hole per class. The constant c was to be fixed from V85's capacity
losses before any run.

## Measurement on V85's 15 lost V67 presentations

H was measured with W26's dry component pass, counting every component.

| input | H | components | time V67 needed |
|---|---|---|---|
| wphp_subset_4_4 | **68** | 4 | **6.8 s** |
| wphp_2_16 / wphp_subset_2_16 | 528 | 16 | 5.6 s |
| sched_adder_4_400 | 472 | 66 | **1.4 s** |
| a240 timetabling (×4) | 487–524 | 65–73 | 2.6–3.1 s |
| wphp_adder_4_16 | 1,040 | 16 | 4.4 s |
| wphp_adder_2_32 | 2,080 | 32 | 7.9 s |
| wphp_sinz_3_32 | 3,104 | 32 | 7.0 s |
| F114 g10_17 / g10_18 / f3d_g8_9 / f3d_g8_13 | 4,848–5,226 | 64–80 | 7.3–8.4 s |

## Finding

**H does not predict the time needed,** so no constant c can be chosen.

* `wphp_subset_4_4` needs 6.8 s with H = 68.
* `sched_adder_4_400` needs 1.4 s with H = 472.
* The F114 inputs have the largest H but are not capacity decisions; V67
  decided them near the limit, apparently by CDCL.
* Cost depends on the per-component proof difficulty: capacity k, the
  encoder, and whether isomorphic classes are reused. The total number of
  hole variables does not capture it.

**No run was made.** A formula in H would be fitted to noise.

**The direct alternative is W57:** a fixed larger capacity slice (3 or 4 s)
traded against the CDCL slice, measured on V85's inputs.
