# V100: verifier coverage for parity certificates with RUP exclusions and exactly-k groups

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V100.

* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py)
  is now 480 lines and still standard library only.
  * `eo_xor` gains an option, `"rup_exclusions": true`. With it, a group's
    pairwise exclusion may be RUP with respect to the source instead of
    being a source clause. This mirrors `lit_counting`.
  * New kind **`ek_xor`**: groups `[[lits], k]`. Each must be present as
    every (d−k+1)-subset of its literals (at least k true) and every
    (k+1)-subset of their negations (at most k true). It then implies
    XOR(lits) = k mod 2, with negated literals moved into the right-hand
    side. The equations must sum to 0 = 1.
* **Emitter and tamper suite:** [`experiments/claude_v100_emit_parity.py`](../../experiments/claude_v100_emit_parity.py).
* **Output:** [`run.json`](../../experiments/results/claude-v100-parity-certificates/run.json).
* **Reviewer command (about 5 min):** `python3 -m experiments.claude_v100_emit_parity`.

## Results

| source | kind | certificates | standalone verified |
|---|---|---|---|
| [V98](2026-12-09-V98-parity-heldout.md): matchings with Sinz / ladder / commander at-most-one, and odd 4-block covers (with renamed copies) | `eo_xor` with RUP exclusions | 38 | **38** |
| [V99](2026-12-09-V99-even-colouring.md): even colouring on 6- and 10-regular graphs (with renamed copies) | `ek_xor` | 24 | **24** |

There are **0 disagreements** with the in-run checks, and verification took
2.0 s in total.

## Tamper suite: 174 / 174 rejected

| mutation | copies | rejected |
|---|---|---|
| drop one group | 62 | 62 |
| negate one literal of one group | 38 | 38 |
| change one group's k by one (`ek_xor`) | 24 | 24 |
| **SAT sources:** all genuine groups of each SAT control | 50 | 50 |

The 50 SAT-source forgeries use only genuine groups, recognized on the
satisfiable instance itself. Their equations do not sum to 0 = 1, so they
test the parity rule directly, as V75 did for capacity.
