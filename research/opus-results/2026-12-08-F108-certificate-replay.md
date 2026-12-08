# F108: one-command certificate replay for the sixteenth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F100.

* **Base revision:** `6f55ac69` (run started on `6df55e26`; no checked file changed in between).
* **Replay command (~60 min):** `python3 -m experiments.claude_f108_certificate_replay`
* **Code:** [`experiments/claude_f108_certificate_replay.py`](../../experiments/claude_f108_certificate_replay.py),
  extending F94's replay.
* **Output:** [`run.json`](../../experiments/results/claude-f108-certificate-replay/run.json).

## Setup

* **Verdicts.** Every UNSAT verdict F106's route returns directly
  (direct-only plus overlap: 252 + 37 = **289**), keyed by
  (panel, name) and matched to a certificate by input hash (F82's rule).
* **Sources.** F94's sources plus [F107](2026-12-08-F107-family3-certificates.md)'s
  33 class-representative certificates (family 3 and f2_g7_29). All are
  rebuilt and checked from saved artifacts; nothing is taken from the router.

## Results

| source | accepted | CPU s |
|---|---:|---:|
| F35 (forced weak lane + DPLL) | 26 | 13.6 |
| F38 (implication cycles + DPLL) | 17 | 0.0 |
| F45 (RUP) | 4 | 0.1 |
| F49 (F17, both-sides) | 120 | 429.2 |
| F53 (seven groups) | 11 | 189.4 |
| F57 (eight groups) | 12 | 463.6 |
| F74 (collapsed) | 10 | 174.2 |
| F77 (RUP) | 27 | 1.0 |
| F85 (class-representative) | 9 | 238.6 |
| F94 (assembled-split inputs) | 20 | 745.1 |
| **F107 (family 3, f2_g7_29)** | **33** | 1,310.9 |
| **total** | **289 / 289** | 3,565.7 |

* **289 checked, 289 accepted, 0 missing.**
* **Separator refutations.** None of these sources uses R1's
  `replay_refutation`, the checker V1 found to accept a forged separator
  proof. R1's 27 UNSAT verdicts in F106 are covered by F77's saved RUP
  proofs, checked on the original clauses with F45's checker (the F77 row
  above).
* **Next.** F115 extends this to F114's 292 verdicts with F113's compact
  certificates for f3d_g8_7, 23 and 25.
