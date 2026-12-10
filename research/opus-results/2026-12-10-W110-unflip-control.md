# W110: sign-exactness control for un-flipping

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W110 (negative control).

## Question

W98's renaming certificates depend on one premise: the standalone verifier's `capacity_hall` check is sign-exact.

* A certificate should be accepted exactly when its literal signs match the CNF's signs.
* Flipping the same variable set in both the CNF and the certificate should keep it accepted. In proof lines, only the hole's own variables are flipped.

If the verifier ignored signs anywhere, W98's un-flipped certificates (and the gains W99–W103 built on them) could be artefacts.

## Setup

* **Certificates:** the 58 stored W98 certificates, from W94's renamed sources (`certs_w98`).
  * 16 families: the W66 / W68 at-most-one encodings, W82's binary-through-XOR, adder for k = 1–3, and W76 mixed.
  * 1,616 holes in total.
* **Verifier:** the standalone `verifier/verify_certificate.py`, unchanged.
* **Random set G:** 30 % of the variables, seeded by `zlib.crc32` of the id. |G| ranges from 19 to 6,216.

Each certificate is checked in five arms:

| arm | CNF | certificate | expected |
|---|---|---|---|
| orig | original bytes | stored | accept |
| pos | flipped on G | `unflip(cert, G)` + dedupe | accept |
| stale | original bytes | pos's certificate | reject |
| single | original bytes | one pigeon variable re-flipped | reject |
| aux | original bytes | one auxiliary variable of one hole (in its local clauses, in no pigeon) re-flipped in that hole only | reject |
| naive | flipped on G | as pos, but every variable of G is flipped in proof lines too (W98's first version) | reported |

## Result

| arm | accepted | rejection reason |
|---|---|---|
| orig | **58 / 58** | — |
| pos | **58 / 58** | — |
| stale | **0 / 58** | `bad pigeon` 58 |
| single | **0 / 58** | `bad pigeon` 58 |
| aux | **0 / 58** | `local clause not in source` 58 |
| naive | 0 / 58 | `hole 0: lemma not RUP` 58 |

* **The premise holds on every certificate.**
  * Renaming invariance (pos) holds.
  * Every wrong sign is rejected, both a pigeon sign (stale, single) and a hole's local-clause sign (aux).
* **The naive flip fails because of overlapping ids, not by chance.**
  * The verifier numbers each hole's counter variables from just above that hole's top variable.
  * Those ids coincide with other holes' variables, and 30 % of them fall in G.
  * Flipping them breaks the counter lemmas, so the RUP check catches it on hole 0 every time.
  * This confirms W98's fix: flip only the hole's own variables in proof lines.
* **Verification cost is invariant under renaming.** The pos arm costs the same as the original (41.6 s vs 43.5 s summed; the largest is about 19.5 s both ways, source 00125).

## Limits

* The control tests sign errors that the generators could plausibly make: whole-set, single-pigeon and single-auxiliary errors.
* It does not test adversarial certificates crafted to pass. The verifier's soundness argument covers that, not this control.
* The stale, single and aux arms stop at the first membership check (pigeon or local clause). So for wrong signs on source literals, the RUP check on proof lines is exercised only through the naive arm.

## Files

* Code: `experiments/claude_w110_unflip_control.py`
* Result: `experiments/results/w110-unflip-control/run.json`
