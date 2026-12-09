# V82: a structural gate for the capacity step (negative)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V82.

* **Code:** [`experiments/claude_v82_structural_gate.py`](../../experiments/claude_v82_structural_gate.py).
  The panel run was not executed, because the pilot already settles the
  question (below).

## Goal

[V80](2026-12-09-V80-gate-control.md) showed that V67's gate measures the
noise rather than the structure, so cheap noise defeats it. The goal was a
gate that keeps the capacity step off F114's group sources (each costs
about 2 s even under V67's budget) without depending on noise.

## Candidate tested

The gate works per component, before any proof attempt. A component is
tried only if its local clauses contain either:

* **(a) a register:** an auxiliary variable whose support has at least 2
  hole variables, computed by `V68.supports` as the fixpoint over the
  clauses that define it;
* **(b) a complete subset family:** all C(|W|, L) all-negative clauses of
  one length L ≥ 3 over a set W of at least L + 1 pigeon variables.

The first version allowed L ≥ 2 in (b). F114's binary exclusion cliques
then matched as capacity-1 holes, which the Hall step already covers, so
(b) was restricted to L ≥ 3.

## Pilot on F114 (9 slow inputs from V53 / V55)

Every input still uses the full 2 s budget: the gate skips **0**
components. Inspecting `g6_8` explains why. Its 8 hole components have
30–168 pigeon variables and 250–1,630 local clauses, and **10–15 genuine
registers each, counting 15–83 hole variables**.

**Conclusion.** F114's groups really are counter-like encodings over the
pigeon variables. Their components have no provable small capacity, so
CDCL decides them instead. No test on the *form* of the encoding can
separate them from capacity families: the difference lies in the encoded
bound, which only the capacity search, or something as expensive, can
find.

## What remains possible

| option | consequence |
|---|---|
| keep V67's fraction gate | cheap, but an adversary can defeat it with noise (V80) |
| per-component budget (for example 0.2 s) | caps F114 at about 8 × 0.2 s; loses large capacity instances that need more |
| order capacity after a CDCL slice | needs a nested CPU timer around V36 |
| make the proof search itself cheaper | V81 (greedy start) cuts the satisfiable sweeps that dominate the cost |

The recommendation is V81's greedy start plus a per-component budget,
measured together in the next freeze. The fraction gate should stay only
as a cost heuristic, with V80's weakness documented. It does not affect
soundness.
