# V115: standalone verification of V95, V109 and V110 certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V115.

* **Emitter:** [`experiments/claude_v115_emit_more.py`](../../experiments/claude_v115_emit_more.py).
* **Verifier:** [`verifier/verify_certificate.py`](../../verifier/verify_certificate.py).
* **Output:** [`run.json`](../../experiments/results/claude-v115-more-certificates/run.json).
* **Reviewer command (about 5 min):** `python3 -m experiments.claude_v115_emit_more`.

## Results

| source | kind | emitted | standalone verified |
|---|---|---|---|
| [V95](2026-12-09-V95-ordering-proofs.md): ordering principle, n ≤ 40, original and renamed | `rup` (generated lemmas) | 10 | **10** |
| [V109](2026-12-09-V109-modq-heldout.md): Count_3 / Count_5 under encoded at-most-one and noise | `eo_modq` with `rup_exclusions` | 48 | **48** |
| [V110](2026-12-09-V110-random-3lin.md): random 3-LIN over Z_3 and Z_5 | `linear_modq` (q = 3 and 5) | 34 | **34** |

There are **0 disagreements** with the in-run checks. Verification took
10.9 s in total.

## Tamper suite: 90 of 92 rejected; the 2 accepted are valid proofs

| mutation | copies | rejected |
|---|---|---|
| `eo_modq`: shift one group's coefficient | 48 | 48 |
| `linear_modq`: shift one vertex term's constant | 34 | 34 |
| `rup`: drop the middle lemma | 10 | 8 |

**The two accepted copies are valid refutations, not forgeries.** Both are
n = 10 ordering proofs, the original and its renamed copy. **V18
independently accepts** both shortened proofs. With n = 10 the lemma after
the dropped one, B_{m−1}(i), still follows by unit propagation through the
axioms, because the chain is short.

As in V71, a syntactic mutation does not always produce an invalid
certificate. At larger n, the 8 dropped lemmas were needed, and those
copies were rejected.

## Verifier coverage

Every certificate family produced in this series (V48–V113) now has
standalone verification:

* the rup / xor / counting / hall / lit_counting runs (V51, V79);
* capacity_hall (V64, V71);
* eo_xor (V97, V100);
* ek_xor (V100);
* eo_modq (V103, V115);
* linear_modq (V107, V115).
