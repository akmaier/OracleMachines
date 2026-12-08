# F77: certification audit of the twelfth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F74.

* **Base revision:** `07227e73` (with F75's run).
* **Replay command (under a minute):** `python3 -m experiments.claude_f77_certification_audit`
* **Code:** [`experiments/claude_f77_certification_audit.py`](../../experiments/claude_f77_certification_audit.py),
  which is F60's code pointed at F75 with F74's g = 9 certificates added.
* **Output:** [`run.json`](../../experiments/results/claude-f77-certification-audit/run.json)
  and 27 RUP proofs (`*.rup`).

## Result: 227 / 227 UNSAT verdicts certified, 0 uncovered

| step | verdicts | certificate |
|---|---:|---|
| f16_split (g = 2–6) | 120 | F49: F17 split certificates |
| f16_split (g = 7) | 11 | F53 |
| f16_split (g = 8) | 12 | F57 |
| f16_split (g = 9) | 10 | **F74**: pruned + collapsed certificates |
| f7_states | 26 | F35 |
| r1_separator | 27 | RUP proofs (F45's prover and checker; regenerated as in F60) |
| c3 | 16 | F38 |
| r6_parity | 1 | F38 |
| cycle_repair_router | 4 | F45 |
| **all** | **227** | |

## How certificates are matched

* **By hash.** Each certificate's source hash comes from the run it was
  made on, and must equal F75's hash for that input:
  * F29 for F35, F38 and F45;
  * F43 for F49;
  * F50 for F53;
  * F55 for F57;
  * F74's saved certificates for g = 9.
* **What they cover.** The g ≤ 8 split certificates are F17-format: every
  joint cover is refuted, with no pruning. They certify the UNSAT verdict
  itself, however the route reached it, so F75's pruning and collapse
  need no separate certificate there.
* **SAT verdicts.** Every one carries a model that `trial()` checked
  against the original clauses.
