# V44: forgery suite for the GF(2) and counting certificates

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V44.

* **Base revision:** `e54a82cd`.
* **Replay command (seconds):** `python3 -m experiments.claude_v44_certificate_forgeries`
* **Code:** [`experiments/claude_v44_certificate_forgeries.py`](../../experiments/claude_v44_certificate_forgeries.py).
* **Output:** [`run.json`](../../experiments/results/claude-v44-certificate-forgeries/run.json).

## Genuine certificates

* **V40 (GF(2)):** Tseitin with 6, 20 and 100 vertices.
* **V41 (counting):** PHP(n+1, n) with n = 4, 8 and 12.

All are accepted.

## Forgeries (every one must be rejected)

| GF(2) forgery | rejected |
|---|---:|
| certificate missing one equation (sum not empty) | 3 / 3 |
| one right-hand side flipped | 3 / 3 |
| source missing one clause of a certified equation | 3 / 3 |
| the genuine certificate against the **satisfiable** even-charge Tseitin on the same graph | 3 / 3 |
| an equation over variables absent from the source | 3 / 3 |
| **total** | **15 / 15** |

| counting forgery | rejected |
|---|---:|
| a hole that is not a clique (one (¬a ∨ ¬b) removed from the source) | 3 / 3 |
| two pigeons sharing a variable | 3 / 3 |
| a pigeon variable missing from every hole | 3 / 3 |
| a variable in two holes | 3 / 3 |
| \|P\| = \|H\| (one pigeon dropped) | 3 / 3 |
| a pigeon clause not in the source | 3 / 3 |
| a pigeon with a negative literal | 3 / 3 |
| **total** | **21 / 21** |

## Renaming

| | GF(2) | counting |
|---|---|---|
| genuine certificate transported by a variable permutation | accepted 3 / 3 | accepted 3 / 3 |
| ... and found again by the search | 3 / 3 | 3 / 3 |
| genuine certificate under a **signed** renaming (right-hand side flips with the parity of negated variables) | accepted 3 / 3; found 3 / 3 | **format does not apply; search finds 0 / 3** |

## Reading

* **Both checkers reject every forgery tried.** That includes pairing a
  genuine Tseitin certificate with the satisfiable source on the same
  graph.
* **The counting certificate is not invariant under signed renaming.**
  Pigeons must be all-positive clauses and holes are cliques of
  all-negative binaries. Flipping the sign of some variables hides the
  pigeonhole structure, which is still there, and neither the format nor
  the search sees it.
* **The fix is to define the certificate on literals.** Pigeons become
  clauses whose literals are distinct. Holes become sets of literals that
  are pairwise excluded by clauses (¬ℓ₁ ∨ ¬ℓ₂). The counting argument is
  unchanged. This belongs to V45 (encoding robustness).
