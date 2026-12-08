# F60: certification audit of the tenth union

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F57.

* **Base revision:** `ae178c5c` (with F59's run).
* **Replay command (under a minute):** `python3 -m experiments.claude_f60_certification_audit`
* **Code:** [`experiments/claude_f60_certification_audit.py`](../../experiments/claude_f60_certification_audit.py).
* **Output:** [`run.json`](../../experiments/results/claude-f60-certification-audit/run.json)
  and 27 RUP proofs (`*.rup`) in the same directory.

## Method

* **Matching.** Every UNSAT verdict in F59 is matched to a certificate for
  the same source and the same step.
* **Hashes.** Each certificate's source hash comes from the union run it
  was made on, and must equal F59's hash for that (panel, name):
  * F29 for F35, F38 and F45;
  * F43 for F49;
  * F50 for F53;
  * F55 for F57.
* **r1_separator verdicts.** R1 replays its refutation table inside the
  route but saves no per-input artifact. Here each source gets a RUP proof
  from F45's prover, accepted by F45's independent checker. The proofs are
  saved.

## Result: 217 / 217 UNSAT verdicts certified, 0 uncovered

| step | verdicts | certificate |
|---|---:|---|
| f16_split | 120 | F49: F17 split certificates (both-sides rule) |
| f16_split (g = 7) | 11 | F53 |
| f16_split (g = 8) | 12 | F57 |
| f7_states | 26 | F35: weak lane under the forced state, refuted by independent DPLL |
| r1_separator | 27 | **F60: RUP proofs** (new, saved) |
| c3 | 16 | F38: route certificate re-checked, source refuted by DPLL |
| r6_parity | 1 | F38 |
| cycle_repair_router | 4 | F45: RUP proofs |
| **all** | **217** | |

Every SAT verdict of F59 carries a model that `trial()` checked against
the original clauses. Every verdict of the tenth union is therefore backed
by an artifact that can be checked independently of the router.
