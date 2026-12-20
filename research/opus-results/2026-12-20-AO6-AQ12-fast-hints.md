# AO6 / AQ12 — AN6's hint generator gives sub-second hinted checks on all four small certificates, each generated in under 12 s (AK7 C9 / K4 / Petersen j = 3, AL2 Q6). On AN7's 327,567-line Q8 certificate the hinted check takes 7.94 s (AQ12: under 10 s, yes), but hint generation took 6,754 s (AO6's 60 s target: no). Closed from the December 17 run's record, which had been left In progress

Tasks (todo.md):

- **AO6:** AN6's hint generator applied to AK7's j = 3 lifts, AL2's Q6 and AN7's Q8 certificate gives hinted checks under 1 s each, with hint generation under 60 s each.
- **AQ12:** AN6's hinted format on AN7's Q8: hinted check under 10 s, with generation time reported.

**Run.** `experiments/claude_ao6_fast_hints_lifts.py`, base `49b1a7099`. It started December 17 and finished at 11:17 that day, at load about 26. The record is `experiments/results/ao6-fast-hints-lifts/run.json` (1.4 KB). It is untracked in the working tree, per this session's instructions on that directory, and reproduced in full below.

The rows were left "In progress" and found stale by D20-13's index cross-check.

| Certificate | Lines | Hints | Generation CPU | Generation < 60 s | Hinted check | < 1 s | Reference (unhinted) check | Same verdict |
|---|---|---|---|---|---|---|---|---|
| AK7 C9 j = 3 | 27,151 | 137,085 | 7.01 s | yes | ACCEPT, 0.19 s | yes | ACCEPT, 9.19 s | yes |
| AK7 K4 j = 3 | 35,491 | 181,601 | 8.84 s | yes | ACCEPT, 0.27 s | yes | ACCEPT, 11.40 s | yes |
| AK7 Petersen j = 3 | 37,291 | 184,959 | 11.12 s | yes | ACCEPT, 0.33 s | yes | ACCEPT, 14.92 s | yes |
| AL2 Q6 / 6 | 17,299 | 141,102 | 11.17 s | yes | ACCEPT, 0.17 s | yes | ACCEPT, 13.59 s | yes |
| **AN7 Q8 / 8** | 327,567 | 3,461,001 | **6,754.2 s** | **no** | ACCEPT, **7.94 s** | no | ACCEPT, 5,834.33 s | yes |

**Answers.**

- **AO6: yes for the four small certificates.** Hinted checks take 0.17–0.33 s and hints generate in 7–11 s, against 9–15 s for unhinted checks. **No for AN7's Q8**: generation needed 6,754 s.
- **AQ12: yes, the check fits.** The hinted check on Q8 is 7.94 s, under 10 s, against 5,834 s for the unhinted array check. The cost has moved into hint generation (6,754 s), as V20-05 / Y20-06 later found for Mycielski M9. A constructive-hint route (V20-07 style) is the way to avoid it.
