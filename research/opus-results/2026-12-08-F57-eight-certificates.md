# F57: certificates for F55's eight-group split refutations

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F52.

* **Base revision:** `a9852d80`.
* **Replay command (~13 CPU min):** `python3 -m experiments.claude_f57_eight_certificates`
* **Code:** [`experiments/claude_f57_eight_certificates.py`](../../experiments/claude_f57_eight_certificates.py),
  which is F53's code with the g = 8 inputs swapped in.
* **Output:** [`run.json`](../../experiments/results/claude-f57-eight-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f57-eight-certificates/certificates.json).

## Setup

* **Inputs.** The 12 g = 8 inputs that F55 decides with the split. Hashes
  and truth are asserted against F55's rows.
* **Certificates.** F17's `make_certificate` and `check`, both under
  `F42.both_sides()`.
* **What the checker does.** It works from the original clauses:
  * recaptures the groups;
  * checks the clash literals in the original demand rows;
  * requires the cover list to equal all joint minimal covers;
  * rebuilds all 256 strong kernels, matches their hashes, and refutes each
    with the independent DPLL.
* **No reuse.** No F47/F48/F52/F58 reuse is active, so the checker stays
  independent of the fast path.
* **Forgery.** On the first source, one cover is dropped.

## Results

* **Accepted: 12 / 12**, with 256 covers each.
* **Forgery rejected** ("cover list differs from all joint minimal covers").
* **Cost.** Making a certificate takes 29.6–34.6 CPU s; checking takes
  29.6–35.4 s, 387.5 s in total. That is about 0.13 s per kernel, which
  matches the unaccelerated split cost.

With F49 and F53, all 143 split refutations over F55's 1,129 inputs have
accepted certificates.
