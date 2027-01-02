# January 2 afternoon manuscript check

[Research checkpoint 92268547](https://github.com/akmaier/OracleMachines/commit/92268547cbe13fe093cebd3b2666323e71bc4859) records the [proof and scope](../../../../research/opus-results/2027-01-02-afternoon-review.md). Section 13.83 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) extends the strict threshold to one more chain length and bounds all continuations of the specified two branches. A return to a branch table at arity 91 invalidates the previous argument. Counting after the last return proves the bound. The smallest example still has lengths 30 through 74 open for other branches.

The [checks](checks.json) cover 29 evidence files. All three [replays](../../../../experiments/results/cnf-opus-jan02-afternoon-review/) reproduced twice. They verify the 789 submitted small decisions, 105 further equality tests, the collision at the edge of the two-branch construction and the example of a returning table.

The draft keeps all 163 proofs in [v40](../../2027-01-02-v40/publication.json) and adds two. The 534-page build has no LaTeX warnings or bad boxes. Pages 1, 524–527 and 534 were inspected visually. Both new links on page 526 point to the research checkpoint.

The [live check](prior-publication-check.json) confirmed that both public PDF links now serve v40 byte for byte. The afternoon draft is retained for the next daily revision.
