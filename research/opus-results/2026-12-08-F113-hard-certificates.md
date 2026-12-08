# F113: compact certificates for the six formerly over-cap inputs

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F111.

* **Base revision:** `ad1dcdf8`.
* **Replay command (~100 min):** `python3 -m experiments.claude_f113_hard_certificates`
* **Code:** [`experiments/claude_f113_hard_certificates.py`](../../experiments/claude_f113_hard_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f113-hard-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f113-hard-certificates/certificates.json).

## Setup

* **Inputs.** f2_g8_19 and f2_g8_20 (F80), and f3d_g8_7, 13, 23 and 25
  (F102). F110 refutes all six at cap 4,096; F114 decides f3d_g8_7, 23 and
  25 at cap 3,072.
* **Certificates.** F85's class-representative certificates under F42's
  both-sides rule, stored without `covers` ([F111](2026-12-08-F111-compact-certificates.md)).
  F111's compact checker re-enumerates the joint covers, re-probes, checks
  each mapping to a representative of the same signature class, rebuilds
  each representative kernel by replay and refutes it.
* **Forgery.** On the first input, one cover is mapped to a representative
  with a different signature.

## Results

| input | pruned covers | representative kernels | make CPU s | check CPU s |
|---|---:|---:|---:|---:|
| f2_g8_19 | 4,608 | 3,584 | 688.2 | 646.8 |
| f2_g8_20 | 13,024 | 3,360 | 611.8 | 591.3 |
| f3d_g8_7 | 2,368 | 1,728 | 295.0 | 298.5 |
| f3d_g8_13 | 12,928 | 3,456 | 662.5 | 660.7 |
| f3d_g8_23 | 6,351 | 1,841 | 341.7 | 336.1 |
| f3d_g8_25 | 1,536 | 2,560 | 450.4 | 426.5 |

* **Accepted: 6 / 6. Forgery rejected.**
* **File size: 2.7 MB** for all six.
* **Check cost: 2,960 CPU s**, about 0.17 s per representative kernel. The
  checker uses replay plus DPLL, not assembly or the UP pre-check, so it is
  about 70× slower per kernel than the route (F110: about 2.3 ms).
* **Reading.** All three structured unknowns of F114 (f2_g8_19, f2_g8_20,
  f3d_g8_13) now have checked UNSAT certificates, although the frozen
  route does not decide them within 10 s. V2 asks for proof production and
  checking charged to the source under the same deadline; these costs
  (5–11 min per input) are far outside it.
