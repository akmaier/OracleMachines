# A5 — Optimal repair encodes vertex cover; the SAT decision stays easy

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`; uses the A2 theorem.
* **Command (<1 s):** `python3 -m experiments.claude_a5_vertex_cover_encoding`
* **Code:** [`experiments/claude_a5_vertex_cover_encoding.py`](../../experiments/claude_a5_vertex_cover_encoding.py).

## Encoding

$\mathrm{enc}(G)$ for any graph $G=(V,E)$ without isolated vertices:
* **private bits:** $b_0$, plus one fresh bit $z_e$ per edge;
* **anchor type** $A=\{+b_0\}$ on a **required** width-4 odd-parity table.
  With 4 ports it has the highest multiplicity, so the unique most frequent
  complementary pair recovers it;
* **vertex type** $T_v=\{+b_0\}\cup\{+z_e : e=(v,w),\,v<w\}\cup\{-z_e : e=(u,v),\,u<v\}$
  on an **optional** width-3 table (3 ports, all-disabled allowed).

## Theorem

For every graph $G$, minimum type deletions equal the minimum vertex cover
of $G$.

*Proof.* Every vertex type overlaps $\mathrm{supp}(A)=\{b_0\}$ and agrees with
$A$ there. So all vertex types are retained and positively oriented, and the
A2 premise holds. Normalized, two vertex types disagree exactly on $z_e$ when
they are the two endpoints of $e$, and on nothing else. So the disagreement
graph **is** $G$. By A2, a deletion set admits a completion iff it is a
vertex cover of $G$.
* (≥) Every admissible deletion set is a cover.
* (≤) Every cover is admissible.

∎

**Corollary.** Computing a minimum repair is NP-hard for unrestricted inputs,
because minimum vertex cover reduces to it.

**Input growth** is linear:
* $|E|+1$ private bits;
* $|V|+1$ types;
* $3|V|+4$ ports;
* $3|V|+6|E|+4$ binary clauses;
* $|V|+8$ table rows.

## Verification, from the CNF without generator labels

For every input the script checks four things from the CNF:
* the anchor recovered from the binary clauses, with the router's
  unique-max complementary-pair rule re-implemented, equals $\{+b_0\}$ through
  the renaming;
* the recovered disagreement graph equals $G$;
* exhaustive minimum deletion, solving the parity completion for **every**
  subset of vertex types, equals brute-force minimum vertex cover;
* every completion-admitting set is a cover and every cover admits a
  completion.

| graphs | presentation | count | all four checks | minimum vertex cover distribution |
|---|---|---:|---|---|
| all labelled graphs on 4 vertices, no isolated vertex | canonical | 41 | **pass** | 1: 4, 2: 36, 3: 1 |
| same | signed 612383 | 41 | **pass** | same |
| all labelled graphs on 5 vertices, no isolated vertex | canonical | 768 | **pass** | 1: 5, 2: 380, 3: 382, 4: 1 |

## What this implies for original SAT decisions

| sample | vertices / edges | clauses | source | route decision | greedy set-asides vs minimum cover |
|---|---|---:|---|---|---|
| $K_4$ | 4 / 6 | 64 | SAT | **SAT**, < 1 ms, model lifted | 3 vs 3 |
| $C_5$ (odd cycle) | 5 / 5 | 62 | SAT | **SAT**, < 1 ms | 3 vs 3 |
| Petersen | 10 / 15 | 142 | SAT | **SAT**, < 1 ms | **7 vs 6** |

The outcomes are identical under signed 612383.

* **The hardness is in optimization, not in decision.** On
  $\mathrm{enc}(G)$, *finding a minimum* repair is as hard as vertex cover,
  yet *deciding* the source is trivial: enable one anchor port and switch
  everything else off. The router decides every sample immediately with a
  non-minimum repair; greedy uses 7 types on Petersen against a minimum of 6.
* **The separation runs in both directions:**
  * **A5:** optimal repair can be NP-hard while the SAT decision is easy.
  * **A1/A4:** the SAT decision can require a **non-minimum** repair, and a
    minimum one can lose the verdict.

  So a solver should not aim for optimal repair. It should aim for an
  admissible repair (A4). Any inclusion-minimal cover, which greedy finds in
  polynomial time, suffices whenever no required table is emptied.
* **Coverage.** Nothing about unrestricted SAT coverage follows, in either
  direction. The construction shows only that the repair *objective* is
  NP-hard, not that SAT decisions on this family are.

## Limits

* Small graphs are checked exhaustively, with up to 5 vertices; the theorem
  covers all graphs. The route samples go up to 10 vertices and 15 edges.
* In $\mathrm{enc}(G)$ the vertex tables are optional. With required vertex
  tables, A4's admissibility constraint combines with the cover constraint.
  "Minimum admissible cover" is then vertex cover with forbidden vertices,
  still NP-hard in general, and the decision may become non-trivial. That
  was not studied.
