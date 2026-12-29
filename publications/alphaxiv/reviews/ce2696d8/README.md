# December 29 noon manuscript check

Checkpoint [ce2696d8](https://github.com/akmaier/OracleMachines/commit/ce2696d85d560eb4f189da289468fb18f6d47fc3) contains the [proof review](../../../research/opus-results/2026-12-29-noon-review.md) and [certificates](../../../experiments/results/cnf-opus-dec29-noon-review/counts.json). The [manuscript](../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) adds Proposition 13.18 on pages 478–479. With one named and at most one private variable, singleton leaves and binary joins, there are exactly 28 classes among 98 satisfiable declared originals under both exposure rules. The two-private-variable census gives 38,129 nonempty families at a fixed boundary. Their distinguishability is open.

The [checks](checks.json) cover 30 evidence files. N29-03–06 replayed byte for byte. Two runs of the new checker agreed exactly. It verifies all 55 pairs of fibres under each rule, the 16 incompatible BI splits, the IP tree on 1,477 partial inputs and the individual deletion controls.

The 487-page draft preserves all 124 proof blocks of the previous draft and adds one. I inspected pages 1, 478, 479 and 487. The final build had no warnings or bad boxes. The PDF remains local at `paper/oraclemachines-ce2696d8.pdf`.

**Publication remains on hold.** Automatic approval review previously declined the alphaXiv upload because it could not confirm approval for the specific PDF. This review made no upload or submission. The [public check](prior-publication-check.json) confirmed that v36 is live and matches the archived PDF byte for byte. Author order, AI disclosure and the publication registry are unchanged.
