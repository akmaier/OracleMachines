# F42: preferring templates observed on both sides decides every g = 6 input

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F40.

* **Base revision:** `d6060c75`.
* **Command (1,824 s wall):** `python3 -m experiments.claude_f42_pinned_anchor`
* **Code:** [`experiments/claude_f42_pinned_anchor.py`](../../experiments/claude_f42_pinned_anchor.py).
* **Output:** [`experiments/results/claude-f42-pinned-anchor/run.json`](../../experiments/results/claude-f42-pinned-anchor/run.json).

## Rule

`preferred_both_sides` ranks demand/complement pairs in this order:

1. by the number of **observed classes** in the pair, 1 or 2;
2. then by members;
3. then by F21's smallest-witness tie-break.

**Why this fixes the flip.** A cross-table y end inflates a single class
(F40), and that inflated pair has only one observed class. The base pair
has both its demand and its complement observed. So the anchor no longer
flips.

**Soundness.** The template is a heuristic choice, and replay re-verifies
admissions, exclusions and bounds for any template.

**Scope.** The variant is active only in the group step of F23's dispatcher.

## Results (140 g = 6 inputs: F25's 60 and F32's 80, 0 wrong)

| | F23 (frozen) | both-sides rule |
|---|---:|---:|
| SAT decided | 99 / 99 | 99 / 99 |
| UNSAT decided | 35 / 41 | **41 / 41** |
| joint covers | 64, 96 or 128 | **64 on all 140** |
| max CPU when decided | 6.96 s | 7.25 s |

* **6 gained and 0 lost.** The gains are g6_45 and F32's hit_2, hit_3,
  hit_11, hit_12 and hit_15. Under F23 all six hit the budget. Now each is
  refuted by the split at 64 covers, in 6.8–7.3 s.
* **hit_0 is decided by both arms.** Under F23 the router fallback
  decides it in 3.12 s. Under the variant the split refutes it in 6.84 s,
  which is slower but still within budget.
* **Every group has 2 minimal covers** (840 groups). This agrees with F44:
  the anchor changes only on hit groups.

## Consequence

With this rule, the split's reach depends only on g. All g ≤ 6 inputs fit
the production cap and budget. g = 7 needs a 1.55× faster split (F46),
which F47 and F48 target. F43 freezes the rule into the union.
