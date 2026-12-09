# V97: `eo_xor` certificates in the standalone verifier

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V97.

* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py),
  444 lines, standard library only. It now has a new kind, `eo_xor`.
* **Emitter and tamper suite:** [`experiments/claude_v97_emit_eo_xor.py`](../../experiments/claude_v97_emit_eo_xor.py).
* **Output:** [`run.json`](../../experiments/results/claude-v97-eo-xor-certificates/run.json).
* **Reviewer command (about 1 min):** `python3 -m experiments.claude_v97_emit_eo_xor`.

## Kind

The certificate field is `"groups": [[lits], ...]`. The verifier checks
three things:

* each group is in the source as an at-least-one clause together with all
  its pairwise exclusions (¬a ∨ ¬b), so the group implies XOR(group) = 1;
* a negated literal ¬v contributes v to its equation and flips the
  right-hand side;
* the equations sum to 0 = 1: every variable occurs an even number of
  times, and the right-hand sides add up to 1.

A model would satisfy every group's equation and therefore their sum, which
is impossible. Because negations only move into the right-hand side, the
kind does not depend on literal signs.

## Results

* **34 / 34** of V96's UNSAT certificates were emitted and verified, both
  originals and renamed copies:
  * complete graphs K_m with m = 5–21;
  * random d-regular graphs with d = 4, 6 and up to 161 vertices.
* There are **0 disagreements** with V96's in-run checker. Verification
  took 0.11 s in total.

## Tamper suite: 120 / 120 rejected

| mutation | copies | rejected |
|---|---|---|
| drop one group (the sum no longer reaches 0 = 1) | 34 | 34 |
| drop one exclusion clause of a used group from the CNF, re-hashed | 34 | 34 |
| negate one literal of a group (its clause is not in the source) | 34 | 34 |
| **SAT sources:** all genuine exactly-one groups of each even K_m (right-hand sides sum to 0) | 18 | 18 |

The re-hashed exclusion drops are rejected by the semantic check, not by
the hash. The SAT-source forgeries consist of genuine groups, so they test
the counting rule itself, as V75 did for capacity.
