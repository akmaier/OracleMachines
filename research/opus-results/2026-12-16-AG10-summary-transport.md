# AG10: A compact summary can replace a group in an arbitrary context exactly when it has the same projection relation on the interface. I prove both directions below. On AC9's edge-predicate group (24 random graphs, 336 contexts, every composed formula transported by a held-out signed permutation and every verdict checked), the cover summary agrees with the original on all 336, both SAT (300) and UNSAT (36). The equal-cost missing-edge summary is separated by 26 contexts: all 24 distinguishing pins (UNSAT → SAT), plus 2 random contexts where it turns SAT into UNSAT

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG10.

## Composition argument

**Setting.**
* A group F has interface variables I and internal variables H.
* A summary S has the same interface I and its own internal variables H′.
* A context K shares only I with F and S; its other variables are disjoint from H and H′.
* Proj(F) = {p ∈ {0, 1}^I : F restricted to I = p is satisfiable}.

**Theorem.**
* (a) If Proj(F) = Proj(S), then for every such K, K ∧ F is SAT iff K ∧ S is SAT.
* (b) If Proj(F) ≠ Proj(S), the context K_p = "the unit clauses of p", for any p in the symmetric difference, separates them.

**Proof.**
* (a) K ∧ F is SAT iff some assignment α to K's variables and I satisfies K, and α|_I ∈ Proj(F), because H appears only in F and can be chosen independently. The same holds for S with Proj(S), so equal projections give equal answers.
* (b) K_p ∧ F is SAT iff p ∈ Proj(F), and likewise for S. ∎

**Consequence.** "Equal cost" does not matter, only the projection does. Two summaries with the same gate count can differ, and a single pin context exposes the difference. A summary that agrees on every pin is safe in every context.

## Experiment (`experiments/claude_ag10_summary_transport.py`)

**Group and summaries** (AC9's fragments over interface v₁ … v_n, o):

| role | fragment | gates |
|---|---|---|
| group | direct A(G) | one AND per edge |
| summary | cover circuit B(G, C), C a greedy vertex cover | \|C\| ANDs |
| equal-cost control | B(G, C′), \|C′\| = \|C\|, one cover vertex swapped so one edge (u, w) is uncovered | \|C′\| ANDs |

**Graphs.** 24 random graphs with n = 6–9 and edge probability 0.4 (seed `ag10:graph`).

**Contexts (14 per graph).**
* 12 random 3-clause contexts over the interface plus 6 fresh variables, with 4–60 clauses (seed `ag10:ctx`).
* The distinguishing pin (v_u, v_w, ¬o).
* A non-distinguishing pin (¬v_u).

**Transport.** Every composed formula, K ∧ A, K ∧ B(C) and K ∧ B(C′), is renamed by a held-out signed permutation with literal and clause shuffle (seed `ag10:transport:…`, never used before).

**Checking.** Each formula is decided by V89 CDCL and checked on its own bytes: models by evaluation, refutations by `check_rup`.

**Results files:** `run.jsonl` `3cb024f1…`, `run.json` `233f48c6…`.

| | count |
|---|---|
| composed contexts | 336 (24 graphs × 14) |
| originals (K ∧ A) | SAT 300, UNSAT 36 (12 random, 24 distinguishing pins) |
| checked verdicts | 336 / 336 per arm (original, summary, control) |
| **summary agrees with original** | **336 / 336** |
| control agrees with original | 310 / 336 |
| control on the distinguishing pin | UNSAT → SAT on **24 / 24** |
| control on the non-distinguishing pin | SAT → SAT on 24 / 24 |
| control on random contexts | 2 disagreements, both SAT → UNSAT: graph 8 `random2` (uncovered edge (1, 2)) and graph 17 `random11` (uncovered edge (2, 4)) |

## Reading

* **The cover summary is safe in every context tested, as the theorem predicts.** Its projection equals the group's (AC9's exhaustive check), and transport by held-out signed permutations changes nothing.
* **The equal-cost control fails in both directions.**
  * It admits the uncovered edge's pin with o = 0, turning UNSAT into SAT, because it under-approximates the edge predicate.
  * Some random contexts that need o = 1 with only the uncovered edge available become UNSAT, turning SAT into UNSAT.
* **Equal cost or equal shape says nothing about safety.** Only projection equality does, and it is decidable on the interface by AC9's per-pin propagation check before any reuse.

## Files

* Code: `experiments/claude_ag10_summary_transport.py`
* Results: `experiments/results/ag10-summary-transport/run.jsonl`, `run.json`
