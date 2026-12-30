# December 30 evening manuscript check

[Checkpoint 9163e9e5](https://github.com/akmaier/OracleMachines/commit/9163e9e5021e70dc076865f835fd5f4baa84f12c) contains the [proof and scope](../../../../research/opus-results/2026-12-30-evening-review.md). Section 13.66 of the [manuscript](../../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) gives a necessary range for a reversal under one additional clause. It also gives a counterexample to the proposed linear estimate. The question of separation inside that range and the general substitution implication remain open.

The [checks](checks.json) cover 35 evidence files. All three Opus submissions and all three [independent replays](../../../../experiments/results/cnf-opus-dec30-evening-review/) reproduced twice. There are 11,550 arithmetic comparisons, seven large parameter sets and 24 reduced trees with two negative controls each. The independent enumeration counts 31,632 original/type incidences across 26,365 satisfiable originals. The deletion check retains the units of variables whose last nonunit occurrence disappears.

The 502-page draft preserves the 132 proof blocks from the afternoon draft, including all 130 from v37, and adds one. Pages 1, 492–494 and 502 were inspected visually. The final build had no warnings or bad boxes.

The [live check](prior-publication-check.json) confirmed that today's [alphaXiv v37](https://www.alphaxiv.org/abs/2611.bounded-domain-sat-compiled-knowledge-amortized-reasoning) still matches its archived PDF byte for byte. This draft is for the next daily release.
