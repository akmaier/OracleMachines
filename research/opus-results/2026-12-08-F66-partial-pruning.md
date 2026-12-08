# F66: pruning joint covers refuted by a one- or two-group partial choice

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F63.

* **Base revision:** `20e2332b`.
* **Replay command (~40 min):** `python3 -m experiments.claude_f66_partial_pruning`
* **Code:** [`experiments/claude_f66_partial_pruning.py`](../../experiments/claude_f66_partial_pruning.py).
* **Output:** [`run.json`](../../experiments/results/claude-f66-partial-pruning/run.json).

## Change (split only)

`pruned_groups_step` is F16's group step, copied verbatim, with one change
in the split.

1. **Probes.** Before enumerating joint covers, it runs one probe per cover
   index k: every group takes cover min(k, n − 1), and the probe runs
   through discover and replay. These are the same calls `strong_unsat`
   makes, and every (group, cover) pair appears in some probe. The step
   records each group's excluded ports per cover from the probes'
   certificates.
2. **Pruning.** A joint cover is pruned when some active table, all of whose
   ports lie in groups, has every enabled port excluded under the cover's
   choices. That table's strong clause is empty, so the kernel is refuted.
   Only the other covers get `strong_unsat`.
3. **Fallback.** If a probe declines, pruning is off for that input.

**Soundness.** A group's exclusions depend only on its own forced ports
(F52's precondition, checked on 2,199 covers). The checks below confirm
this independently.

## Results

| set | inputs | verdicts identical | joint covers | pruned | kernels built | CPU unpruned → pruned | speedup | max pruned |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| g = 7 | 11 | 11 | 1,408 | 786 | 622 | 18.75 → 11.73 s | 1.60× | 1.54 s |
| g = 8 | 12 | 12 | 3,072 | 1,920 | 1,152 | 44.55 → 23.73 s | 1.88× | 3.40 s |
| g = 9 | 10 | 10 | 5,120 | 3,224 | 1,896 | 84.97 → 44.89 s | 1.89× | 9.52 s (g9_39) |

The group step runs with F58's hoisted replay, at cap 128 / 256 / 512.

* **Soundness spot check (g = 7 and g = 8): 2,706 / 2,706 pruned covers
  confirmed.** For each, the kernel was rebuilt; it contains the empty
  clause and `strong_unsat` is True.
* **The pruned counts equal F63's empty-clause counts exactly** (786 and
  1,920). The pruning finds every empty-clause kernel and nothing else.
* **Equivalence on the tenth union.** All 143 of F59's split inputs (g = 2–8)
  are still refuted, with 4,359 covers pruned and 3,825 kernels built.
* **g9_39 gets no pruning** (0 of 512 pruned; F71 explains why). It stays
  at about 9.5 s for the group step.

## Reading

* Pruning roughly halves the split at g ≥ 8. With F70's state search, 9 of
  10 g = 9 refutations take 2.0–5.4 s in production (F70).
* **The certificate side is open.** F17's checker still rebuilds every
  kernel, including pruned ones. F67 adds a checkable record of the
  probes and the emptied table per pruned cover.
* **F68** freezes F66 + F70 as the eleventh union. F72 (kernel-hash memo)
  addresses g9_39.
