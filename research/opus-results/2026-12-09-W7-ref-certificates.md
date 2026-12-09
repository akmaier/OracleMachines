# W7: standalone check of key-reused modular certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W7.

* **Checker:** [`verifier/verify_linear_ref.py`](../../verifier/verify_linear_ref.py),
  new, standard library only.
* **Code:** [`experiments/claude_w7_ref_certificates.py`](../../experiments/claude_w7_ref_certificates.py).
* **Output:** [`run.json`](../../experiments/results/w7-ref-certificates/run.json).
* **Replay:** `python3 -m experiments.claude_w7_ref_certificates [OUTDIR]`,
  about 35 min, dominated by the plain verification.

## Why a separate file

`verifier/verify_certificate.py` is hashed by the W8, W8b, W21 and V85
manifests, so it is left unchanged. The reference rule lives in its own
checker, which reuses that file's DIMACS reader and normalization.

## Rule

A `linear_modq` vertex term may carry `"ref": j`, naming an earlier vertex
term that was enumerated. The checker recomputes both vertices'
**positional forms**:

* the group sizes;
* the sorted local clauses, with every literal written as (group position,
  position in the group, sign).

It requires equal forms, equal positional coefficients and equal c mod q.
Only then does it skip enumeration. Everything else is unchanged:

* groups present and pairwise disjoint;
* local clauses in the source;
* edge terms;
* the final 0 = nonzero.

**Soundness.** Equal positional forms give identical allowed-tuple sets
under the positional bijection. So an equation valid on the enumerated
vertex is valid on the referencing one.

## Results

**Inputs:** W3's 48 UNSAT sources, Tseitin mod 3 and mod 5 (original,
renamed, charge-perturbed). Each certificate is emitted twice, with W3's
cross-source canonical order:

* **plain:** every vertex enumerated;
* **ref:** repeated vertex terms cite their representative.

| | certificates | verified | CPU (total / max) |
|---|---|---|---|
| plain, original verifier | 48 | 48 | 1,103 s / 119 s |
| plain, new checker | 48 | 48 | 1,107 s |
| **ref, new checker** | 48 | **48** | **460 s / 42 s (−58 %)** |

* 1,366 of 2,160 vertex terms are checked by reference.
* There are 0 disagreements between the three checks.
* On reference-free certificates the new checker accepts exactly what the
  original verifier accepts, at the same cost.

### Tamper suite: 182 / 182 rejected

| mutation | made | rejected |
|---|---|---|
| wrong ref (an earlier term with a different form or coefficients) | 38 | 38 |
| form change (one local clause dropped from a referencing vertex) | 48 | 48 |
| coefficient shift on a referencing term | 48 | 48 |
| forward ref | 48 | 48 |

The rejection reasons are "positional form, coefficients or constant
differ" (134) and "ref must name an earlier enumerated vertex term" (48).

## Conclusion

W3's reuse is now checkable outside the run. That cuts verification CPU by
58 % with no loss of soundness.
