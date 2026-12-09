# V103: `eo_modq` certificates in the standalone verifier

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V103.

* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py)
  is now 508 lines and still standard library only. It has a new kind,
  **`eo_modq`**, with the fields `q` (prime) and `groups: [[lits], c]`.
  * Each group must be a unit clause, or an at-least-one clause together
    with all its pairwise exclusions. Every model therefore satisfies the
    integer equation Σ(±x) = 1 − (number of negated literals).
  * Under the coefficients c, every variable's coefficient must vanish mod q
    while the constant does not.
* **Emitter and tamper suite:** [`experiments/claude_v103_emit_modq.py`](../../experiments/claude_v103_emit_modq.py).
* **Output:** [`run.json`](../../experiments/results/claude-v103-modq-certificates/run.json).
* **Reviewer command (about 2 min):** `python3 -m experiments.claude_v103_emit_modq`.

## Results

[V101](2026-12-09-V101-count3.md)'s Count_3 certificates: **22 / 22**
emitted and verified, original and renamed, with **0 disagreements**.
Verification took 1.2 s in total.

## Tamper suite: 80 / 80 rejected

| mutation | copies | rejected |
|---|---|---|
| drop one group | 22 | 22 |
| change one group's coefficient | 22 | 22 |
| claim q = 2 instead of 3 | 22 | 22 |
| **SAT sources:** all genuine groups of each satisfiable control, with coefficient 1 | 14 | 14 |

Verifier coverage now spans every certificate kind produced in this
series: rup, xor, counting, hall, lit_counting, capacity_hall (with
sequential and tree counters), eo_xor (with optional RUP exclusions),
ek_xor and eo_modq.
