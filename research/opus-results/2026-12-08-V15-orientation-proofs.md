# V15: PR witnesses fail; an orientation split gives original-clause RUP proofs for all 33 sources

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V15.

* **Base revision:** `6e210da7`.
* **Replay command (~45 min):** `python3 -m experiments.claude_v15_pr_export`
* **Code:** [`experiments/claude_v15_pr_export.py`](../../experiments/claude_v15_pr_export.py).
* **Output:**
  * [`run.json`](../../experiments/results/claude-v15-pr-export/run.json);
  * [`proofs/*.rup.gz`](../../experiments/results/claude-v15-pr-export/proofs/):
    one proof per source, DIMACS clause lines, 40 MB uncompressed.

## Part 1: PR export of the cover case (as asked)

**The attempt.** For f3_g6_10's representative cover X₀, each of the 107
strong-kernel clauses was tried in order over F = source + case + accepted
lines:
* first as RUP;
* else as a PR line with an SPR witness (C true);
* else with a UPC witness (C true plus its unit-propagation closure).

The PR condition F|¬C ⊨_UP F|ω is checked by a checker written for this
task.

**Result.**
* 97 lines are RUP, 3 are PR with the SPR witness, and **7 are rejected**.
  The kernel's refutation then fails.
* The minimal failing condition: for C = (¬3645 ∨ ¬2193), the clause
  (¬4295 ∨ 3645) of F|ω is not implied by UP.
* **Why.** A fixed witness must also decide whether *other* ports are
  enabled, and F13's model map leaves them as M had them.
* **What it would take.** A witness for F13's step needs either the
  orientation of M (a case split) or a substitution-based notion (SR)
  where the witness may depend on the model.

## Part 2: split on orientation instead (found while doing part 1)

**Orientation lists.** F17's clash groups, recomputed from the source,
give each group's plus-type and minus-type ports.

**O(o)** disables, per group, all minus ports (o_g = +) or all plus ports
(o_g = −). Single-orientation enabling says every model fits some o.

**Proof shape** (all lines RUP from the **original clauses**, checked by
F45's independent checker; no router code, kernels or covers in the
checker):

* **Leaves.** For each o ∈ {+,−}^g, the clause L(o) = OR of the ports
  O(o) disables.
  * If source + O(o) is UP-refuted (most leaves), L(o) is RUP directly.
  * Otherwise one group's minimal covers are split under the leaf:
    * lines L(o) ∨ ports(X), one per cover X;
    * the group's port clauses that UP derives from the source;
    * F45's RUP proof of the covering formula, with every line widened by
      L(o).
* **Merges.** For a prefix o′ and group j:
  * for each minus port m of group j, the line L(o′) ∨ ¬m. It is RUP:
    with m on, the clash rows switch every plus port of j off.
  * then the line L(o′).
* **Root.** The empty clause.

## Results (V2's 33 sources)

| | value |
|---|---|
| proofs accepted by F45's checker | **33 / 33** |
| leaves needing a cover split | 13 leaves in 8 sources; all others UP-refuted |
| proof lines | 878 – 4,967 (g = 6: 878–1,346; g = 8: 3,361–4,967) |
| proof size | 0.33 – 2.9 MB uncompressed |
| build CPU | 0.65 – 10.2 s |
| check CPU (F45's list-scanning checker) | 10.0 – 108.3 s, median 17.6 s |

**Forgeries on the first source:**
* The empty clause alone is **rejected**.
* An unjustified unit (a minus port asserted on) followed by the empty
  clause is **rejected**.
* A leaf shortened by one port is **accepted**, and correctly so. The
  shorter clause is itself RUP, so the proof stays valid. This is not a
  forgery.

## Reading

* **V5's obstruction concerned the cover split, not the source.** Splitting
  on orientation (2^g leaves) instead of on covers makes almost every leaf
  UP-refutable.
* **Every one of the 33 sources now has a complete RUP proof from its own
  clauses**, checkable with no trusted router code: no replay, no kernels,
  no locality premise. V2's compact certificates trust the router's replay
  inside the checker.
* **The proof checks offline.** With F45's naive checker, the check costs
  10–108 s. V18 asks whether a watched-literal checker fits it into V2's
  cold 10 s deadline.
