# X9: independent capacity-certificate controls (W112 adder, W111 modulo totalizer)

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X9.

## Setup

* **Instances:** weak PHP(2n + 1, n) with k = 2 and n = 3, 4, 5. Two families:
  * W112's adder, with its linear certificate;
  * W111's modulo totalizer (p = 2), with its tree-counter certificate.
  * That gives 6 base pairs, all accepted.
* **Edits:** each control changes the bytes or the certificate in **one** way. 6 seeded edits per kind and instance give 36 per kind.
  * The edited CNF is written as DIMACS with the **correct sha256 of the edited bytes**, so the checker gets past the digest rule.
  * The standalone `verifier/verify_certificate.py` checks it, unchanged.
* **Independent check:** every edited CNF is also solved by V89's CDCL, capped at 60 CPU s. Any SAT model is checked on the edited bytes by `verifier/verify_model.py`.
  * An acceptance on a satisfiable CNF would be saved with its model.
  * There were none. The CDCL cap was never hit.
* **Command:** `python3 -m experiments.claude_x9_capacity_controls` (with the scratchpad venv's Python)

## Result (36 per kind; 6 for the base)

| kind | what changes | accepted | edited CNF SAT (model checked) | rejection reason |
|---|---|---|---|---|
| base | nothing | **6 / 6** | 0 | — |
| sign_local | one literal of a defining clause, CNF only | 0 | 21 (21) | local clause not in source (36) |
| drop_local | one defining clause removed, CNF only | 0 | 22 (22) | local clause not in source (36) |
| sign_pigeon | one literal of a pigeon clause | 0 | 36 (36) | bad pigeon (36) |
| drop_pigeon | one pigeon clause removed | 0 | 36 (36) | bad pigeon (36) |
| ref_perm | a `ref` hole's `lits` permuted (CNF unchanged) | 0 | 0 | bad reference (36) |
| ref_target | a `ref` pointing at itself or a later hole | 0 | 0 | bad reference (36) |
| sign_local_both_carrier | the same sign edit in the CNF **and** in hole 0's `local` (the proof-carrying hole) | 0 | 25 (25) | **lemma not RUP (26)**; bad reference (10) |
| drop_local_both_carrier | the same clause dropped from the CNF and from hole 0's `local` | 0 | 25 (25) | **lemma not RUP (26)**; bad reference (10) |
| sign_local_both_ref | the same sign edit in the CNF and in a `ref` hole's `local` | 0 | 22 (22) | bad reference (36) |
| drop_local_both_ref | the same clause dropped from the CNF and from a `ref` hole's `local` | 0 | 22 (22) | bad reference (36) |
| shuffle (harmless) | CNF clause order permuted | **36** | 0 | — |
| duplicate (harmless) | one clause duplicated | **36** | 0 | — |
| relabel_rows (harmless) | two pigeon rows swapped in the CNF and the certificate (counter ids untouched) | **36** | 0 | — |
| relabel_signs (harmless) | W98's un-flip on a random 30 % sign set (CNF and certificate) | **36** | 0 | — |

* **Incorrectly accepted refutations: 0.**
  * Of 216 CNF-only and reference edits, none was accepted, including 173 that made the CNF satisfiable (each with a checked model).
  * Of 144 consistent CNF + certificate edits, none was accepted, including 94 that made the CNF satisfiable.
* **Harmless changes: 144 / 144 accepted.** These are shuffles, duplicates, nonidentity row relabelings and sign relabelings.
* **Which rule rejects what:**
  * CNF-only edits stop at the **membership** rules: every pigeon and every local clause must occur in the source.
  * Consistent edits to the proof-carrying hole reach the **semantic** rule. 26 / 36 are rejected because a proof line is no longer RUP. That includes 25 / 25 edits that made the CNF satisfiable, and 1 edit that left it UNSAT but broke the proof (sound, incomplete).
  * The other 10 are rejected at the **reference** rule: hole 0's canonical form changed, so the `ref` holes no longer match.
  * Consistent edits to a `ref` hole are always rejected by the reference rule, because its canonical form no longer equals the carrier's.
* **Not covered:** adversarial certificates built to pass, for example a fresh proof for a weakened hole. An honest emitter cannot certify false claims (W95). The verifier's soundness argument covers the rest, not this control.

## Files

* Code: `experiments/claude_x9_capacity_controls.py`
* Result: `experiments/results/x9-capacity-controls/run.json` (every edit, reason, CDCL verdict and model check). No unsound files were produced, so `files/` is empty.
