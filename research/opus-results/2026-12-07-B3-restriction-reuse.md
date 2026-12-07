# B3 — Repeated components reached by one restriction: a counted zero

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~20 s):** `python3 -m experiments.claude_b3_restriction_reuse`
* **Code:** [`experiments/claude_b3_restriction_reuse.py`](../../experiments/claude_b3_restriction_reuse.py).
* **Inputs:** the same 61 non-selector misses as B1: 57 historical (archive
  hash verified) and 4 random 100-variable controls.

## Method

* **Branching.** For every variable $v$ of every input, apply both
  restrictions $v=0$ and $v=1$ with the existing `restrict` and `propagate`
  from `cnf_residual_dag`. A propagation conflict closes a branch. Each
  residual is split into the connected components of its primal graph.
* **Signed isomorphism.** Each component becomes a coloured graph: literal
  nodes, complement edges, and clause nodes joined to their literals. A
  colour-preserving isomorphism of these graphs is exactly a signed variable
  renaming that maps one clause set onto the other.
* **Pipeline.**
  1. Size invariants: variables, clauses and width histogram.
  2. Weisfeiler–Lehman hash, three rounds. A WL difference proves
     non-isomorphism.
  3. VF2 proposal.
  4. **Checked bijection:** complements are preserved, the map is a signed
     variable bijection, and the mapped clause set equals the target clause
     set.
* **Pairs examined:** every pair of components across and within the two
  branches of each $v$.
* **Reuse arm,** for any verified pair: solve one representative per class,
  map its model through the bijection and check it on the original clauses,
  and compare with solving both branches without reuse.
* **Budget:** all search is charged against ten CPU seconds per input.

## Result: zero repeated components

| quantity | value |
|---|---:|
| inputs | 61 |
| branches examined ($2n$ per input) | 6,144 |
| branches closed by propagation | 0 |
| components per branch residual | **1 on every branch of every input** |
| candidate pairs (here, the two branch residuals of each variable) | 3,072 |
| pairs with equal size invariants | 334 |
| … with equal WL hash | **0** (all 334 provably non-isomorphic) |
| verified bijections | **0** |
| inputs where reuse applies | **0** |
| max search CPU per input | 0.30 s, all within budget |

* **Preserved same-size near-match:** archive id 978 at variable 10. Both
  branch residuals have 31 variables and 131 clauses (5 binary, 126 ternary),
  but their WL hashes differ, so the checker rejects the pair as
  non-isomorphic.
* **Checker self-test.** The VF2 and bijection path was never reached on the
  archive, so it was exercised directly on the archive-978 residual.
  * A copy under a random signed renaming is **verified**.
  * A copy with one literal's sign flipped is **rejected**, already by the WL
    hash.

## Interpretation

* **Restriction does not split these formulas.** No single assignment
  disconnects any of the 61 misses, consistent with B1's
  $\kappa=\delta\ge4$. Removing one variable cannot disconnect a 4-connected
  graph.
* **The two branches are never alike.** Of 334 same-size pairs, none even
  passes the WL hash. So "repeated components reached by restriction" does
  not occur at depth 1 on this panel.
* **Comparison with the no-reuse arm is empty here.** Reuse never applies, so
  both arms coincide. The no-reuse cost is plain branching, which the router
  already performs.

## Limits

* Depth 1 only: one assigned variable, both values. Deeper restrictions, or
  restriction combined with propagation chains, were not searched.
* The WL hash is used only to *reject*, which is sound. VF2 and the explicit
  bijection check are the acceptance path, validated by the self-test only.
