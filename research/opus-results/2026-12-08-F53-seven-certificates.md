# F53: certificates for F50's seven-group split refutations

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F49.

* **Base revision:** `0f4a4056`.
* **Replay command (~5.5 CPU min):** `python3 -m experiments.claude_f53_seven_certificates`
* **Code:** [`experiments/claude_f53_seven_certificates.py`](../../experiments/claude_f53_seven_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f53-seven-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f53-seven-certificates/certificates.json).

## Setup

* **Inputs.** The 11 g = 7 inputs that F50 decides with the split.
  Hashes and truth are asserted against F50's rows.
* **Certificates.** F17's `make_certificate` and `check`, both under
  `F42.both_sides()`, the rule F50's group step uses. The split cap plays no
  part, because the certificate lists every joint minimal cover.
* **What the checker does.** It works from the original clauses:
  * recaptures the groups;
  * checks the clash literals in the original demand rows;
  * requires the cover list to equal all joint minimal covers;
  * rebuilds all 128 strong kernels, matches their hashes, and refutes each
    with the independent DPLL.
* **Forgery.** On the first source, one cover is dropped.

## Results

* **Accepted: 11 / 11**, with 128 covers each.
* **Forgery rejected** ("cover list differs from all joint minimal covers").
* **Cost.** Making a certificate takes 13.4–15.6 CPU s per input, and
  checking one 13.5–15.1 s. The check total is 158.5 s. This runs
  without F47/F48/F52 reuse, by design, to keep the checker independent.

All UNSAT verdicts decided by F50's dispatch on the seven-group panel are
now certified. F49 and F53 together cover all 131 split refutations of
F50's 1,089 inputs.
