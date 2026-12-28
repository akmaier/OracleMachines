# December 29, 2026 at 00:00 · Substitution with equal counts

The [proof review](../../../../research/opus-results/2026-12-29-midnight-review.md) and [independent checks](../../../../experiments/results/cnf-opus-dec29-midnight-review/counts.json) accompany sections 13.53–13.54 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex).

* Proposition 13.13 separates arbitrarily many substitution responses at common private-variable, clause and literal counts for one or two records per leaf. The width histogram varies. A full description of the completed records remains sufficient.
* Proposition 13.14 removes prescribed unit coverage from the full-cube lower bound for binary joins with at least three variables and leaf cap at most the variable count.

The [build checks](checks.json) cover 30 evidence files. Two identical independent runs checked orbit totals, completion families, 7,890 small leaf sets, width multiplicities and the equal-size example. The example uses integer counts without expanding its exponential record set. The universal results are written proofs. L28-10 and L28-12–15 replayed byte-for-byte, with two matching runs after correcting the nonfull count in L28-13. The checks for L28-09, 11 and 16 covered selected claims.

The 481-page draft retains all 119 previous proof blocks and adds two. I inspected pages 1, 470–473 and 481. The final build had no warnings or bad boxes. The PDF remains local at `paper/oraclemachines-e29ff4c5.pdf`.

**Publication remains on hold.** Automatic approval review previously declined the alphaXiv upload because it could not confirm approval for the specific PDF. This review made no upload or submission. The [public check](prior-publication-check.json) confirmed that v36 is live and byte-identical to the saved copy. Author order, AI disclosure and the registry remain unchanged.
