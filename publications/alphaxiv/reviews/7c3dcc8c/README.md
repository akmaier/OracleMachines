# December 29 dawn manuscript check

Checkpoint [7c3dcc8c](https://github.com/akmaier/OracleMachines/commit/7c3dcc8c9eee0a7a219bd3ffee40c4995bcd951a) covers the [proof review](../../../research/opus-results/2026-12-29-dawn-review.md) and eight M29 submissions. The [manuscript](../../../paper/bounded_domain_sat_and_amortized_reasoning.tex) adds Propositions 13.15 and 13.16 on pages 473–476. The exact spectra hold for each fixed leaf and fan-in cap. Finite labels supplemented by unsigned clause supports and sign counts up to any fixed order still fail for substitution at one named variable. The statement leaves unrestricted private information open.

The [build checks](checks.json) cover 30 evidence files. Seven submissions replayed to identical JSON. For M29-06 the full core and 12 of the 708 extra contexts were replayed. Two independent runs of the dawn checks gave identical output. The large examples use symbolic multiplicities. The all-size conclusions rest on the written arguments.

The 484-page draft preserves all 121 proof blocks of the previous draft and adds two. I inspected pages 1, 473–476 and 484. The final build had no warnings or bad boxes. The PDF remains local at `paper/oraclemachines-7c3dcc8c.pdf`.

**Publication remains on hold.** Automatic approval review previously declined the alphaXiv upload because it could not confirm approval for the specific PDF. This review made no upload or submission. The [public check](prior-publication-check.json) confirmed that v36 is live and matches the archived PDF byte for byte. The author order, AI disclosure and publication registry are unchanged.
