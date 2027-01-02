# January 2 evening manuscript check

[Research checkpoint 786d71a3](https://github.com/akmaier/OracleMachines/commit/786d71a36b08ac9b46e6696f1cbb8d12e8f231f2) includes the [proof and scope](../../../../research/opus-results/2027-01-02-evening-review.md). Section 13.84 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) uses two existing clauses to force the guard at the merge. At 62 private positions the construction reaches length 30. The bound is exact for two minimal high nodes with nondecreasing exposure sizes through the merge. Lengths 31 through 74 remain open over all layouts.

The [replays](../../../../experiments/results/cnf-opus-jan02-evening-review/) reproduced byte for byte with two hash seeds. They cover 266 large trees, four small trees checked on all partial inputs and 608 path decisions. The [checks](checks.json) pin 26 evidence files and preserve all 163 proofs from [v40](../../2027-01-02-v40/publication.json) and all 165 from the afternoon draft. Two further proofs bring the total to 167.

The 536-page build passed without LaTeX warnings or bad boxes. Visual inspection covered pages 1, 526–529 and 536. Both new links on page 527 target the verified checkpoint. The [two public downloads](prior-publication-check.json) match today's v40 PDF. This draft is retained for the next daily release.
