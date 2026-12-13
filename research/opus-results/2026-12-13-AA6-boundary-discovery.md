# AA6: on Y10's ten cut-finder misses the boundary relation is discovered without a supplied cut in 10 / 10, every bipartition agrees, forged cuts are rejected 10 / 10, and 3 decisions are new but take 91–787 s

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA6.

## Setup (`experiments/claude_aa6_boundary_discovery.py`)

* **Inputs.** Y10's ten cut-finder misses: the joins Y10 declined with "3 parts" (X110: parts = 3). The bytes come from Y10's panel, and all hashes match Y10's ledger.
* **Per input, with no cut, gadget order or generator supplied:**
  * **discovery:** Y10's cut, the minimum vertex cut between the ends of a double BFS on the primal graph, then the components left when it is removed;
  * **separation:** a split (A, B) of the components is verified iff no clause has variables in both A and B;
  * **groupings:** X110's (A = the component of the first far variable, B = the rest) and **every** nontrivial bipartition of the 3 components;
  * **projections:** for each split, both boundary relations by exhaustive cut assignment, P_A = {σ : A ∧ σ SAT} and P_B likewise (V89, ≤ 8 assignments each). The composed verdict is SAT iff P_A ∩ P_B ≠ ∅;
  * **decision:** X7's closure on the original bytes for X110's split, i.e. a glued model checked against every clause, or the per-σ refutations combined and RUP-checked;
  * **forged cut:** the true cut minus its first variable, presented as a cut. Separation must fail.
* **Clock.** The run is unclocked, as a diagnostic; per-input CPU is reported.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa6_boundary_discovery Y10PANEL WORKDIR`;
  * **base:** `3d472c84`.
* **Results file:** `run.json` sha256 `5f6b5ea5…fff9`.

## Result

| | count |
|---|---|
| cut discovered (2–3 variables, 3 components) | **10 / 10** |
| every grouping's separation verified | **10 / 10** |
| composed verdict equal across X110's grouping and all 3 bipartitions | **10 / 10** |
| forged cut rejected (separation fails: removing 1–2 variables leaves the graph connected) | **10 / 10** |
| decisions by X7's closure, checked on the original bytes | **10 / 10**, all correct (4 SAT, 6 UNSAT) |
| decisions that Y10's v7b and CDCL arms missed (both timed out at 10 s) | **3**: `F1u_F2s_n5_s3` (91 s), `F2u_F3s_n5_s3` (231 s), `F2u_F3u_n5_s3` (787 s) |

* **The boundary relations behave like X7's criterion predicts.**
  * On SAT joins both projections are nonempty and intersect, e.g. 4 and 1 of 4 assignments.
  * On UNSAT joins one side's projection is empty or the two are disjoint. The third bipartition typically gives (4, 0) or (8, 0): one side allows every cut assignment, the other none.
  * The verdict does not depend on which bipartition is chosen.
* **The smallest source** is `F1s_F3s_n4_s2` (483 clauses). There the exact bipartition enumeration and X110's grouping both decide SAT in 0.05 s.
* **The forged cut never passes.** Dropping a cut variable leaves the primal graph connected, and a clause then crosses the claimed split, so the separation check catches it.
* **The three new decisions are new only outside the clock.** All three are n = 5 UNSAT joins whose per-σ CDCL calls take 91–787 s in total, so they are not one-clock decisions. The other seven are decided by v7b and CDCL as well, in under 4 s here.

## Consequence

* **The exact boundary relation is discoverable from the clauses alone** on all ten former misses: cut, components, separation and both projections, with no supplied cut or order. The decision it gives is independent of the grouping.
* **Discovery is cheap, and the projections dominate the cost.** At n = 5 the per-assignment CDCL calls take minutes, which is why these inputs stay outside one clock (as in X110).
* **Counts kept separate as asked:**
  * discovery success: 10 / 10;
  * original decisions: 10 / 10 checked, 3 of them not reached by v7b or CDCL, but only unclocked.

## Files

* Code: `experiments/claude_aa6_boundary_discovery.py`
* Results: `experiments/results/aa6-boundary-discovery/run.json`
