# W33: standalone verification of W8b's blind eo_modq certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W33.

* **Code:** [`experiments/claude_w33_verify_blind_modq.py`](../../experiments/claude_w33_verify_blind_modq.py).
* **Output:** [`run.json`](../../experiments/results/w33-verify-blind-modq/run.json).
* **Replay:** `python3 -m experiments.claude_w33_verify_blind_modq [OUTDIR]`.
  The certificates are regenerated and not committed.

## Setup

**Inputs (228):**

* every W8b input decided by `eo_modq_blind` in its frozen run;
* every W21 input decided by W8b's route.

**Certificates.** Each is re-derived exactly as W8b's step does:

* groups: plain groups, RUP pre-pass groups and units;
* modulus by occurrence counts;
* elimination for prime q, the all-ones combination for composite q;
* in-run check.

Each is written as `eo_modq` with `"rup_exclusions": true` and checked by
`verifier/verify_certificate.py`.

## Results

* **228 / 228 reproduced, emitted and verified**, with 0 disagreements with
  the in-run check. Total standalone verification CPU: 9.6 s.
* **Moduli:** q = 2 (91), 3 (54), 4 (14), 5 (47), 7 (22).
  * The 91 q = 2 certificates come from V98 parity (30), controls (17),
    V109 (16), fresh (16) and W21 (12).
  * On the mod-q families, the first candidate modulus by occurrence
    count was 2, and a mod-2 combination already refutes the input.

### Tamper suite: 813 mutated certificates, 792 rejected

| mutation | made | rejected |
|---|---|---|
| drop the last group | 228 | 228 |
| shift one coefficient | 137 | 137 |
| foreign group (a source clause whose exclusions are not RUP) | 220 | 220 |
| wrong q (q + 1) | 228 | **207** |

## The 21 accepted "wrong q" copies are not forgeries

The `eo_modq` rule is sound for every modulus.

* Every model satisfies each exactly-one group with sum exactly 1, so any
  integer combination of the groups holds over the integers.
* If the combination's variable coefficients vanish mod q′ while its
  constant does not, no model exists. This holds whatever q′ is.

The 21 accepted copies are combinations that happen to be contradictions mod
q + 1 as well:

* 16 use all-ones coefficients: 11 for q = 2 → 3, 3 for 5 → 6, 2 for 3 → 4
  and 1 for 7 → 8;
* 4 use mixed coefficients, for 3 → 4 and 5 → 6.

All 21 inputs are UNSAT, so each accepted copy is a genuine refutation. The
mutation is simply not guaranteed to produce an invalid certificate, and the
verifier is right to accept these.

## Conclusion

W8b's blind modular decisions are now independently checked: 228 / 228.
