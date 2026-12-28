# December 28, 2026 at 20:00 · Strict substitution and binary spectra

The [proof review](../../../../research/opus-results/2026-12-28-evening-review.md) and [independent checks](../../../../experiments/results/cnf-opus-dec28-evening-review/separation.json) accompany sections 13.51–13.52 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex).

* Proposition 13.11 separates infinitely many substitution responses at one named variable even under strict parent visibility. It assumes singleton leaves and fixed fan-in. A finite rule carrying an unbounded private parameter remains possible.
* Proposition 13.12 rules out the UNSAT spectrum {1,3} and gives exactly five spectra across originals at each binary leaf cap. The proof uses normalized, completed refutations over the original variables with redundant additions allowed before the final empty proof line.

The [build checks](checks.json) cover 13 evidence files. Two identical runs checked ten explicit trees, 21 sets of interval inequalities and arithmetic through 64 variables. The uniform conclusions use written proofs. L28-08 replayed byte-for-byte. The L28-07 replay covered the smaller obstruction, both exact controls and the 64 construction bounds.

The 478-page draft preserves all 117 proof blocks from the previous draft and adds two. I inspected pages 1, 468–470 and 478. The final build had no warnings or bad boxes. The PDF remains local at `paper/oraclemachines-ee856d42.pdf`.

**Publication remains on hold.** Automatic approval review previously declined the alphaXiv upload because it could not confirm approval for the specific PDF. This review made no upload or submission. The [public check](prior-publication-check.json) confirmed that v36 is live and byte-identical to the saved copy. Author order, AI disclosure and the registry remain unchanged.
