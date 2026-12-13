# AA14: the common-neighbour factorization equals the edge predicate on complete bipartite graphs at every boundary assignment; one deleted edge gives exactly one false positive, which a selector-frontier guard removes

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA14.

## Setup (`experiments/claude_aa14_edge_factor.py`)

* **Edge predicate** of a bipartite graph G = (L, R, E) on selectors x (OpenGoat Note 1): E(x) = ⋁_{uv∈E}(x_u ∧ x_v).
* **Encodings, with the boundary variables (x and the output e) explicit:**
  * **orig (Tseitin):** y_uv ↔ (x_u ∧ x_v) per edge, and e ↔ ⋁ y_uv. That is 4|E| + 1 clauses.
  * **fact (common-neighbour factorization):** l ↔ ⋁_L x, r ↔ ⋁_R x, and e ↔ (l ∧ r). That is |L| + |R| + 5 clauses.
* **Projected relation.** For each of the 2^{|L|+|R|} boundary assignments of x, the set of e values that extend to a model. Unit propagation decides it, because x determines every auxiliary.
* **Graphs:**
  * K_{a,b} for a, b ∈ {2, 3, 4};
  * the same graphs minus one edge (u₀, v₀);
  * the minus-one-edge graphs inside a CNF with the **selector-frontier guard** (¬x_{u₀} ∨ ¬x_{v₀} ∨ ⋁_{w∉{u₀,v₀}} x_w), which forbids selecting exactly u₀ and v₀ on their own.
* **One original decision.** F = guard ∧ (e) ∧ "at most one selector per side" (pairwise), on K_{3,3} minus (u₀, v₀). It is decided on the factored encoding:
  * **SAT:** the model's x part is extended through the original encoding by propagation and checked against every original clause;
  * **UNSAT variant** (all selectors except u₀, v₀ forced off): the original encoding is refuted and the refutation RUP-checked.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa14_edge_factor`;
  * **base:** `2825b8a4`.
* **Results file:** `run.json` sha256 `d9816be3…025a`.

## Result

| graph | a × b | boundary assignments | orig / fact clauses | disagreements | under the guard | checking CPU |
|---|---|---|---|---|---|---|
| complete | 2×2 … 4×4 (9 graphs) | 16–256 | 17–65 / 9–13 | **0** | 0 | ≤ 11 ms |
| minus one edge | 2×2 … 4×4 (9 graphs) | 16–256 | 13–61 / 9–13 | **exactly 1 each**: x selects exactly {u₀, v₀} | **0** | ≤ 11 ms |

* **On complete bipartite graphs the factorization is exact.** The projected relations agree at every boundary assignment (all 9 sizes, 16–256 assignments each), so the replacement is safe inside **any** CNF over these boundary variables. It saves 8–52 clauses.
* **One deleted edge causes exactly one false positive.** The assignment selecting only u₀ and v₀ gets e = 1 from the factorization (l = r = 1) but e = 0 from the predicate, since that pair is no edge. Every other assignment agrees. This matches the reviewer's finite check.
* **Inside a guarded CNF the replacement is safe again.** The selector-frontier guard excludes exactly that assignment, so the projections agree on every boundary assignment the CNF allows (0 disagreements under the guard, all 9 sizes).

**Decisions on the guarded CNF (K_{3,3} minus one edge):**

| case | factored clauses / original | factored answer | checked on the original |
|---|---|---|---|
| e, at most one selector per side | 19 / 41 | SAT (selects {3, 6}) | **model checked against every original clause** |
| plus all selectors except u₀, v₀ off | 23 / 45 | UNSAT | **original refuted, RUP-checked** |

* **Without the guard, the UNSAT case's factored encoding would be SAT** (selecting exactly u₀, v₀ makes l = r = e = 1), a wrong answer. This follows from the one measured disagreement; it was not run as a separate decision.

## When the replacement is safe

* **Rule:** the factorization may replace E(x) inside F iff the two projections agree on every boundary assignment consistent with F's other clauses.
* **For K_{a,b}:** always.
* **For K_{a,b} minus a set D of edges:** the disagreements are exactly the selections whose left part and right part are both nonempty but span no edge, i.e. complete bipartite "holes" inside D. With one deleted edge that is exactly one assignment, and a single guard clause excludes it.
* **Cost:**
  * checking the agreement exhaustively is 2^{|L|+|R|} propagations;
  * the replacement saves 4|E| − (|L| + |R| + 4) clauses;
  * the guard costs one clause per excluded selection.

  The check is exponential in the boundary width, so it is only practical for small selector frontiers. A general graph needs the disagreement set characterized structurally (the "holes" above) rather than enumerated.

## Files

* Code: `experiments/claude_aa14_edge_factor.py`
* Results: `experiments/results/aa14-edge-factor/run.json`
