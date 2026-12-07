# F12 — F10's exhaustion lemma: analysis and falsification search

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F10.

* **Base revision:** `cc571c73`.
* **Command (31 min wall):** `python3 -m experiments.claude_f12_lemma_search`
* **Code:** [`experiments/claude_f12_lemma_search.py`](../../experiments/claude_f12_lemma_search.py).
* **Output:** [`experiments/results/claude-f12-lemma-search/run.json`](../../experiments/results/claude-f12-lemma-search/run.json).

## Where an abstract proof breaks

The lemma says: every source model satisfies the strong kernel of some joint
choice of minimal covers.

The obvious obstruction is a **mixed-orientation model**. Take a model whose
bits fit a positive type t⁺ and a negative type t⁻ on disjoint supports, with
both enabled. The strong kernel has one orientation Boolean per group, so it
cannot enable both. If required tables force t⁺ in one table and t⁻ in
another, every strong kernel is UNSAT while the abstract table system is SAT.

**In the guarded family this obstruction does not appear.** Adding `[a_i]×3`
and `[N_i]×3` (a half port and its negative mate) for i = 2, 3, with or
without a disagreement edge, gives sources that are UNSAT by Z3. The family's
own seed, lock and connector tables already force one orientation of the
group's bits. A mixed-orientation model would have to violate them.

So the lemma can only hold relative to a family that fixes the orientation of
every repaired group. An abstract proof needs that as a premise: **orientation
forcing**, meaning every source model fits the anchor or its complement on the
anchor support. This premise is stated here, not derived from raw clauses.

## Falsification search

* **Disagreement graphs:** A3's `graph_family` with r = 4 and five graphs:
  none, one edge, path, odd triangle, two disjoint edges.
* **Extra required tables:** drawn from the pool {a₀..a₃, N₀..N₃}. Each graph
  gets all 120 single tables plus 200 random pairs (seed 20261208), for 1,600
  sources in total.

| graph | SAT | UNSAT | SAT sources with all strong kernels UNSAT (counterexamples) | UNSAT refuted by the split | certificate failures |
|---|---:|---:|---:|---:|---:|
| none | 309 | 11 | 0 | 11/11 | 0 |
| edge | 304 | 16 | 0 | 16/16 | 0 |
| path | 302 | 18 | 0 | 18/18 | 0 |
| triangle (odd) | 298 | 22 | 0 | 22/22 | 0 |
| two edges | 304 | 16 | 0 | 16/16 | 0 |
| **total** | **1,517** | **83** | **0** | **83/83** | 0 |

* **No counterexample.** On all 1,517 SAT sources, some joint choice of
  minimal covers has a SAT strong kernel.
* **The split is right on every UNSAT source.** It refutes all 83, consistent
  with Z3.
* Together with F10's 548 inputs, this is 2,148 sources, 0 counterexamples
  and 115/115 UNSAT refuted.

## Status

* **Proved:** nothing beyond the conditional statement.
  * The obstruction above shows the lemma is **false without orientation
    forcing**, in the abstract table system.
  * Inside the guarded family it held on every tested source.
* **What remains for a proof:**
  1. Show that the family's ordinary tables force orientation for every
     model.
  2. Show that, under orientation forcing, a model's enabled types are
     consistent with the completion of some minimal cover X ⊆ Y. The A2
     vertex-cover argument applies once all enabled types share the anchor
     orientation.
* **F10's refutations** of the 32 two-group sources remain conditional on
  step 1, which is supported here by measurement only.

**Update (F13):** Orientation forcing, step 1 above, is **false** on the
family: 22/26 SAT members have models fitting neither the anchor nor its
complement. The lemma does not need it, though. The weaker
single-orientation-enabling premise holds on all 72 checked members and
suffices for a proof. See
[F13](2026-12-07-F13-orientation-forcing.md).
