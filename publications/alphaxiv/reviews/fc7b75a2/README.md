# December 30 noon manuscript check

[Checkpoint fc7b75a2](https://github.com/akmaier/OracleMachines/commit/fc7b75a2f81854296e7d580c747b259484cc4867) contains the [proof and its scope](../../../../research/opus-results/2026-12-30-noon-review.md). Section 13.64 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) spans pages 487–490. Proposition 13.24 closes both open ranges for a single binary clause on the morning family. Under both visibility rules, that clause and any number of fresh units leave the Gray edge and full square indistinguishable. The result extends to a single clause of any width with a true fresh literal. A long clause whose only true literal is the shared variable, combinations of clauses, and general substitution on refutations remain open.

The [checks](checks.json) identify 57 evidence files. P30-09 and P30-12 replayed byte for byte. The independent scripts each reproduced identical output twice. The [bounds](../../../../experiments/results/cnf-opus-dec30-noon-review/bounds.json) cover nine parameter sets. The [288 reduced trees](../../../../experiments/results/cnf-opus-dec30-noon-review/trees.json) cover 31,070 nodes and the checker rejected a premature loss of boundary visibility. The [column replay](../../../../experiments/results/cnf-opus-dec30-noon-review/columns.json) checked 790 cells using 298 upper trees and 492 lower checks.

The 498-page draft preserves all 130 proof blocks in v37 and adds one. Pages 1, 487–490 and 498 were inspected visually. The final build had no warnings or bad boxes.

The [public PDF check](prior-publication-check.json) confirmed that today's alphaXiv v37 matches the archived PDF byte for byte. This draft is for the next daily release.
